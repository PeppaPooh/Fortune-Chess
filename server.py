import sys,json,os,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler
from lan import BoundedServer as ThreadingHTTPServer
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'vendor'))
import chess,chess.engine,chess.polyglot
from opening_books import BOOK_DIR, BOOKS
from bot_models import InferenceError, MAIA3, WARLORD, maia3_move
from concurrent.futures import Future, TimeoutError as FutureTimeout
from functools import lru_cache
import atexit
import logging
import re
import random
import shutil
import subprocess
from lan import COMMAND_LIMIT, SNAPSHOT_LIMIT, LanError, LanService, lan_json
from sound_files import serve_sound, with_sound_files
from game_version import GAME, game_version
from graphics import serve_graphic, registered_files

FROZEN = getattr(sys, 'frozen', False)

def player_directory():
    if not FROZEN:
        return root
    if sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Application Support'
    elif sys.platform == 'win32':
        base = Path(os.getenv('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    else:
        base = Path(os.getenv('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
    return base / 'Fortune Chess'

DATA = player_directory()

ENGINE_NAME = 'stockfish.exe' if sys.platform == 'win32' else 'stockfish'
BUNDLED_ENGINE = root / 'engine' / ENGINE_NAME

def stockfish_command():
    if FROZEN:
        if not BUNDLED_ENGINE.is_file() or not os.access(BUNDLED_ENGINE, os.X_OK):
            raise FileNotFoundError('Missing bundled Stockfish 19. Extract the full Fortune Chess archive again.')
        return str(BUNDLED_ENGINE)
    if os.getenv('STOCKFISH_PATH'):
        return os.environ['STOCKFISH_PATH']
    staged = root / 'build' / 'stockfish' / ENGINE_NAME
    if staged.is_file():
        return str(staged)
    engine = shutil.which('stockfish')
    if engine:
        return engine
    # Finder does not inherit the user's shell PATH.
    if sys.platform == 'darwin':
        for path in ('/opt/homebrew/bin/stockfish', '/usr/local/bin/stockfish'):
            if os.access(path, os.X_OK):
                return path
    return 'stockfish'

# At most one native call and two waiters. 5 + 35 seconds leaves five
# seconds for HTTP transport before the browser's 45-second deadline.
AI_WAIT = 5
AI_RUN = 35
ai_slots = threading.BoundedSemaphore(3)
ai_lock = threading.Lock()
log = logging.getLogger(__name__)


class InvalidChoice(ValueError):
    pass


class BotUnavailable(RuntimeError):
    pass


class BotBusy(RuntimeError):
    pass


def run_bot(operation):
    if not ai_slots.acquire(blocking=False):
        raise BotBusy()
    if not ai_lock.acquire(timeout=AI_WAIT):
        ai_slots.release()
        raise TimeoutError('Bot queue timeout')
    result = Future()

    def run():
        # A native call can outlive the HTTP deadline. Keep its slot and
        # exclusive ownership until it exits, even on client disconnect.
        try:
            result.set_result(operation())
        except Exception as exc:
            result.set_exception(exc)
        finally:
            ai_lock.release()
            ai_slots.release()

    try:
        threading.Thread(target=run, daemon=True).start()
    except Exception:
        ai_lock.release()
        ai_slots.release()
        raise
    return result.result(timeout=AI_RUN)


# Conversion can change the balance between armies without adding any pieces.
COUNT_FLAGS = (chess.STATUS_TOO_MANY_WHITE_PIECES | chess.STATUS_TOO_MANY_BLACK_PIECES |
               chess.STATUS_TOO_MANY_WHITE_PAWNS | chess.STATUS_TOO_MANY_BLACK_PAWNS)

def model_compatible(board):
    return len(board.piece_map()) <= 32 and not (int(board.status()) & ~int(COUNT_FLAGS))

def stockfish_material(board):
    # Conversions can give a side extra pieces. Stockfish 19 rejects FENs
    # where the extra officers outnumber the missing pawns.
    for color in chess.COLORS:
        promotions = sum(max(0, len(board.pieces(piece, color)) - count)
                         for piece, count in ((chess.KNIGHT, 2), (chess.BISHOP, 2),
                                              (chess.ROOK, 2), (chess.QUEEN, 1)))
        if len(board.pieces(chess.PAWN, color)) + promotions > 8:
            return False
    return True


def warlord_move(board, moves, lines):
    """Choose uniformly within 30 cp of the best of up to three root moves."""
    scores = {}
    for line in lines[:3]:
        pv = line.get('pv')
        if pv and pv[0] in moves and 'score' in line:
            scores.setdefault(pv[0], line['score'].pov(board.turn))
    if not scores:
        raise BotUnavailable('Stockfish returned no usable moves')
    best = max(scores.values())
    if best.is_mate():
        # Mate distances are not centipawns. Keep the fastest win or longest defense.
        choices = [move for move, score in scores.items() if score == best]
    else:
        choices = [move for move, score in scores.items()
                   if not score.is_mate() and best.score() - score.score() <= 30]
    return random.choice(choices)


def parse_choice(data):
    if not isinstance(data, dict):
        raise InvalidChoice()
    rating = data.get('rating', 1500)
    if rating == 'lc0':  # Legacy v1.4.0 clients and saves.
        rating = WARLORD
    if rating != WARLORD and (type(rating) is not int or rating not in MAIA3):
        raise InvalidChoice('Unsupported bot')
    random_start = data.get('chess960', False)
    until = data.get('bookUntil', 0)
    if type(random_start) is not bool or type(until) is not int or until not in (0, 3, 4, 5, 6, 7):
        raise InvalidChoice()
    fen, moves = data.get('fen'), data.get('moves')
    if not isinstance(fen, str) or len(fen) > 160 or not re.fullmatch(
            r'[prnbqkPRNBQK1-8/]+ [wb] (?:-|[KQkqA-Ha-h]{1,4}) (?:-|[a-h][36]) [0-9]{1,9} [0-9]{1,9}', fen):
        raise InvalidChoice()
    if not isinstance(moves, list) or len(moves) > 1024:
        raise InvalidChoice()
    for move in moves:
        if not isinstance(move, str) or not re.fullmatch(r'[a-h][1-8][a-h][1-8][qrbn]?', move) or move[:2] == move[2:4]:
            raise InvalidChoice()
    try:
        board = chess.Board(fen, chess960=random_start)
    except ValueError as exc:
        raise InvalidChoice() from exc
    return board, set(moves), rating, until


@lru_cache(maxsize=5)
def warn_book(path):
    log.warning('Cannot read opening book %s. Using Maia.', path, exc_info=True)


def open_book(path):
    # python-chess maps the file before checking record alignment. If its
    # constructor raises, a retained traceback can keep that mapping locked
    # on Windows without ever entering the reader's context manager.
    size = path.stat().st_size
    if not size or size % chess.polyglot.ENTRY_STRUCT.size:
        raise ValueError('Invalid Polyglot book length')
    return chess.polyglot.open_reader(path)


def choose(data):
    board, allowed, rating, until = parse_choice(data)
    if not model_compatible(board):
        return dict(fallback=True, reason='position')
    legal = list(board.legal_moves)
    moves = [m for m in legal if m.uci() in allowed]
    if not moves:
        return dict(fallback=True)
    if rating != WARLORD and not board.chess960 and until and board.fullmove_number <= until:
        path = BOOK_DIR / BOOKS[rating][0]
        try:
            with open_book(path) as book:
                if not len(book):
                    raise ValueError('Empty book')
                blocked = set(legal).difference(moves)
                entry = book.weighted_choice(board, exclude_moves=blocked)
                return dict(move=entry.move.uci(), source='book')
        except IndexError:
            pass  # No eligible line.
        except (OSError, ValueError):
            warn_book(path)
    if rating in MAIA3:
        return run_bot(lambda: dict(move=maia3_move(board, moves, rating).uci()))
    if not stockfish_material(board):
        return dict(fallback=True, reason='position')
    return run_bot(lambda: warlord.search(board, moves))


class Warlord:
    """The AI lock serializes searches. This lock also excludes idle cleanup."""
    def __init__(self):
        self.lock = threading.Lock()
        self.engine = self.timer = None
        self.stopping = False

    def _discard(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None
        if self.engine:
            self.engine.close()
            self.engine = None

    def close(self, timer=None):
        with self.lock:
            # A cancelled timer may already be waiting for this lock.
            if timer is None or timer is self.timer:
                self._discard()

    def shutdown(self):
        with self.lock:
            self.stopping = True
            engine = self.engine
            self._discard()
        if engine:
            engine.returncode.result(timeout=2)

    def search(self, board, moves):
        with self.lock:
            if self.stopping:
                raise BotUnavailable('Game closing')
            try:
                if self.timer:
                    self.timer.cancel()
                    self.timer = None
                if self.engine and self.engine.returncode.done():
                    self._discard()
                if self.engine is None:
                    launch = {'creationflags': subprocess.CREATE_NO_WINDOW} if sys.platform == 'win32' else {}
                    self.engine = chess.engine.SimpleEngine.popen_uci([stockfish_command()], timeout=10, **launch)
                    if self.engine.id.get('name') != 'Stockfish 19':
                        raise BotUnavailable('Warlord requires Stockfish 19')
                    self.engine.configure({'Threads': 1, 'Hash': 64})
                # A unique game token forces ucinewgame (including a hash reset)
                # even for consecutive decisions in the same match.
                lines = self.engine.analyse(board, chess.engine.Limit(time=1.0), game=object(),
                                            multipv=min(3, len(moves)), root_moves=moves,
                                            info=chess.engine.INFO_SCORE | chess.engine.INFO_PV)
                move = warlord_move(board, moves, lines).uci()
                timer = self.timer = threading.Timer(60, lambda: self.close(timer))
                timer.daemon = True
                timer.start()
                return dict(move=move)
            except Exception:
                self._discard()
                raise


warlord = Warlord()
atexit.register(warlord.close)


from datetime import datetime,timezone
from uuid import uuid4
from urllib.parse import unquote
import stat
SAVES=DATA/'saved_games'
LIMIT=32*1024*1024

def directory():
    SAVES.mkdir(parents=True,exist_ok=True)
    if SAVES.is_symlink() or not SAVES.is_dir():
        raise ValueError('Invalid saved_games directory')
    return SAVES

def validate(record):
    if not isinstance(record,dict) or record.get('version') not in (1,2,3,4,5):
        raise ValueError('Unsupported game record')
    if not isinstance(record.get('board'),list) or len(record['board'])!=64 or not isinstance(record.get('events'),list) or not isinstance(record.get('loadouts'),dict):
        raise ValueError('Invalid game record')
    return record

archive_lock = threading.RLock()
RECENT_LIMIT = 30


def recent_directory():
    folder = directory() / 'recent'
    folder.mkdir(exist_ok=True)
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError('Invalid recent directory')
    return folder


def read_json(path):
    if not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size > LIMIT:
        raise ValueError('Invalid file')
    with os.fdopen(os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0)), 'rb') as f:
        return json.load(f)


def read_game(name):
    if not isinstance(name, str) or not name.endswith('.json') or name.startswith('.') or Path(name).name != name or '\\' in name:
        raise ValueError('Invalid name')
    return validate(read_json(directory() / name))


def write_json(path, data):
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()
    if len(raw) > LIMIT:
        raise ValueError('Game too large')
    temp = path.with_suffix('.' + uuid4().hex + '.tmp')
    try:
        with temp.open('xb') as f:
            f.write(raw)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def recent_paths():
    # Only files owned by the rolling archive participate in eviction.
    files = [p for p in recent_directory().glob('*.json')
             if match_id(p.stem) and stat.S_ISREG(p.lstat().st_mode)]
    return sorted(files, key=lambda p: p.stat().st_mtime_ns, reverse=True)


def read_recent(uid):
    if not match_id(uid):
        raise ValueError('Invalid match')
    with archive_lock:
        entry = read_json(recent_directory() / (uid + '.json'))
        if isinstance(entry, dict) and entry.keys() == {'manual'}:
            data = read_game(entry['manual'])
            name = entry['manual']
        else:
            data, name = validate(entry), None
        if data.get('matchId') != uid:
            raise ValueError('Wrong match')
        return data, name


def save_game(record):
    """Keep legacy imports and unidentified snapshots separate from live matches."""
    validate(record)
    with archive_lock:
        name = datetime.now(timezone.utc).strftime('%Y-%m-%d_%H-%M-%S_') + uuid4().hex[:10] + '.json'
        write_json(directory() / name, record)
        return {'name': name}


def checkpoint(record, permanent=False):
    """One live snapshot per match. Once pinned, only its reference can expire."""
    validate(record)
    uid = record.get('matchId')
    if not match_id(uid):
        raise ValueError('Missing match ID')
    with archive_lock:
        recent = recent_directory() / (uid + '.json')
        manual = directory() / ('match-' + uid + '.json')
        # A manual game can be resumed even after it has left the recent list.
        if manual.exists():
            prior = read_game(manual.name)
            if prior.get('matchId') != uid:
                raise ValueError('Wrong manual save')
            if prior.get('winner'):
                # Repeated exports or older copies cannot overwrite a finished game.
                return {'name': manual.name}
            permanent = True
        if permanent:
            write_json(manual, record)
            write_json(recent, {'manual': manual.name})
        else:
            write_json(recent, record)
        for old in recent_paths()[RECENT_LIMIT:]:
            old.unlink()
        return {'name': manual.name if permanent else recent.name}


def game_summary(data, path):
    return dict(name=path.name, time=path.stat().st_mtime * 1000,
                bot=data.get('bot'), rating=data.get('rating', 1500), winner=data.get('winner'),
                chess960=data.get('chess960'), fortune=data.get('fortune', False),
                network=data.get('network') is True, ply=data.get('ply', 0))


def list_games(recent=False):
    games = []
    with archive_lock:
        paths = recent_paths() if recent else directory().glob('*.json')
        for path in paths:
            try:
                if recent:
                    data, manual = read_recent(path.stem)
                    item = game_summary(data, path)
                    item.update(recent=path.stem, manual=manual)
                    if manual:
                        item['name'] = manual
                else:
                    item = game_summary(read_game(path.name), path)
                games.append(item)
            except (OSError, ValueError, RecursionError):
                continue
    return sorted(games, key=lambda g: g['time'], reverse=True)

# The launcher picks a new port each time, so browser storage alone is
# insufficient. Legacy saves record one star per mode and color.
progress_lock = threading.RLock()
PROGRESS = DATA / 'fortune-mode-wins.json'
LEGACY_KEYS = {f'{level}:{side}' for level in (*MAIA3, WARLORD) for side in 'wb'}
STAR_KEYS = {f'{base}:{layout}:{skills}' for base in LEGACY_KEYS
             for layout in ('standard', 'chess960') for skills in ('classic', 'fortune')}


def win_key(result):
    if not isinstance(result, dict):
        return None
    bot, winner = result.get('bot'), result.get('winner')
    if (bot, winner) not in (('b', 'w'), ('w', 'b')):
        return None
    if 'chess960' not in result or type(result.get('fortune')) is not bool:
        return None
    index = result['chess960']
    if index is not None and (type(index) is not int or not 0 <= index < 960):
        return None
    layout = 'standard' if index is None else 'chess960'
    skills = 'fortune' if result['fortune'] else 'classic'
    key = f"{result.get('rating')}:{winner}:{layout}:{skills}"
    return key if key in STAR_KEYS else None


def read_stars(path, allowed=STAR_KEYS):
    try:
        saved = json.loads(path.read_text(encoding='utf-8'))
        return allowed.intersection(v for v in saved if isinstance(v, str))
    except (OSError, ValueError, TypeError):
        return set()


def stars(result=None):
    with progress_lock:
        # Neither older format identifies the modes. Only a saved win can
        # establish which combinations a player actually beat.
        legacy = [PROGRESS.with_name(name) for name in ('fortune-wins.json', 'fortune-stars.json')]
        migrate = not PROGRESS.exists() and any(path.is_file() for path in legacy)
        if migrate:
            old = set().union(*(read_stars(path, LEGACY_KEYS) for path in legacy))
            keys = {key for game in list_games()
                    if (key := win_key(game)) and key.rsplit(':', 2)[0] in old}
        else:
            keys = read_stars(PROGRESS)
        key = win_key(result)
        if not migrate and (not key or key in keys):
            return sorted(keys)
        if key:
            keys.add(key)
        PROGRESS.parent.mkdir(parents=True, exist_ok=True)
        temp = PROGRESS.with_suffix('.' + uuid4().hex + '.tmp')
        try:
            temp.write_text(json.dumps(sorted(keys)), encoding='utf-8')
            temp.replace(PROGRESS)
        finally:
            temp.unlink(missing_ok=True)
        return sorted(keys)


DIALOGUE_FILE=DATA/'dialogue.json'
DIALOGUE_LIMIT=4_000_000

@lru_cache(maxsize=1)
def narrative_defaults():
    return json.loads((root / 'dialogue-defaults.json').read_text(encoding='utf-8'))


def save_dialogue(data):
    if not isinstance(data, dict) or not isinstance(data.get('scenes'), dict):
        raise ValueError('Invalid collection')
    legacy = data.get('format') == 'fortune-dialogue' and data.get('version') == 1
    if not legacy and (data.get('format') != 'fortune-narrative' or data.get('version') != 2):
        raise ValueError('Unknown collection')
    defaults = narrative_defaults()
    ids = set()
    for code, scenes in data['scenes'].items():
        if code not in defaults['scenes'] or not isinstance(scenes, dict):
            raise ValueError('Invalid language')
        for key, lines in scenes.items():
            if key not in defaults['scenes'][code] or not isinstance(lines, list) or not 1 <= len(lines) <= 100:
                raise ValueError('Invalid scene')
            speech = 'first' in defaults['scenes'][code][key][0]
            if legacy and not speech:
                raise ValueError('Unknown legacy scene')
            for row in lines:
                if not isinstance(row, dict) or type(row.get('weight')) is not int or not 0 <= row['weight'] <= 100:
                    raise ValueError('Invalid weight')
                fields = {'narration'}
                if speech:
                    fields.update(('first', 'second'))
                    if 'closing' in row:
                        fields.add('closing')
                if set(row) != fields | ({'weight'} if legacy else {'weight', 'id'}):
                    raise ValueError('Invalid variant')
                if not legacy:
                    uid = row['id']
                    if not isinstance(uid, str) or not re.fullmatch(r'[a-zA-Z0-9._-]{1,120}', uid) or uid in ids:
                        raise ValueError('Invalid ID')
                    ids.add(uid)
                for k in fields:
                    text = row[k]
                    if (not isinstance(text, str) or len(text) > 600
                            or (not speech or k in ('first', 'second')) and not text.strip()):
                        raise ValueError('Invalid text')
                    if not legacy:
                        tokens = defaults['slots'][key].split()
                        rest = re.sub(r'{{|}}|\{(\w+)\}', lambda m: ''
                                      if not m[1] or m[1] in tokens else m[0], text)
                        if '{' in rest or '}' in rest:
                            raise ValueError('Invalid placeholder')
    raw=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    if len(raw)>DIALOGUE_LIMIT:raise ValueError('Dialogue too large')
    temp=DIALOGUE_FILE.with_suffix('.'+uuid4().hex+'.tmp')
    try:
        with temp.open('xb') as f:f.write(raw)
        temp.replace(DIALOGUE_FILE)
    finally:
        temp.unlink(missing_ok=True)
    return {'saved':True}

def game_html():
    html=with_sound_files((root/GAME.name).read_bytes(), root / 'sounds')
    if not DIALOGUE_FILE.exists():return html
    try:
        if DIALOGUE_FILE.is_symlink() or not DIALOGUE_FILE.is_file() or DIALOGUE_FILE.stat().st_size>DIALOGUE_LIMIT:
            raise ValueError()
        raw=DIALOGUE_FILE.read_text(encoding='utf-8')
    except (OSError,ValueError):
        raw='invalid'
    literal=json.dumps(raw,ensure_ascii=True).replace('<',r'\u003c').encode()
    return html.replace(b'const INITIAL_EDITS=null;',b'const INITIAL_EDITS='+literal+b';',1)


# Profiles live beside the old star file because the launcher port changes.
# A revision check prevents two open games overwriting each other's results.
AWARD_KEYS = STAR_KEYS | {f'{mode}:{side}:{layout}:{rules}' for mode in ('local', 'lan')
                          for side in 'wb' for layout in ('standard', 'chess960')
                          for rules in ('classic', 'fortune')}
AWARD_IDS = {f'FC-A{i:03d}' for i in range(1, 123)}
SKILL_IDS = {'brave', 'swift', 'eloquent', 'brutal', 'terrifying', 'prophet', 'inspire'}
AWARD_EVENTS = {'result', 'position', 'move', 'capture', 'defect', 'revival', 'promotion',
                'flight', 'refusal', 'brave'}


def match_id(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{32}', value) is not None


def valid_profile(data):
    def number(value, limit=2**53-1):
        return type(value) is int and 0 <= value <= limit

    def subset(values, allowed):
        return (isinstance(values, list) and len(values) <= len(allowed)
                and all(isinstance(v, str) and v in allowed for v in values)
                and len(set(values)) == len(values))

    if (not isinstance(data, dict)
            or data.keys() != {'revision', 'stars', 'stats', 'awards', 'wins', 'skills', 'streak'}
            or not number(data['revision']) or not number(data['streak'], 3)
            or not subset(data['wins'], AWARD_KEYS) or not subset(data['skills'], SKILL_IDS)):
        return False
    for field in ('stars', 'stats', 'awards'):
        values = data[field]
        if not isinstance(values, dict) or not values.keys() <= (AWARD_IDS if field == 'awards' else STAR_KEYS):
            return False
    if not all(number(v, 3) and v for v in data['stars'].values()):
        return False
    if not all(isinstance(row, list) and len(row) == 3 and all(map(number, row))
               for row in data['stats'].values()):
        return False
    for item in data['awards'].values():
        if (not isinstance(item, dict) or item.keys() != {'id', 'key', 'ply', 'time', 'event'}
                or not match_id(item['id']) or not number(item['ply'])
                or not number(item['time'], 8640000000000000)
                or not isinstance(item['key'], str) or item['key'] not in AWARD_KEYS
                or not isinstance(item['event'], str) or item['event'] not in AWARD_EVENTS):
            return False
    return True


def career(update=None):
    with progress_lock:
        path = PROGRESS.with_name('fortune-career.json')
        if path.exists():
            saved = json.loads(path.read_text(encoding='utf-8'))
            current, completed = saved['profile'], saved['completed']
            if not valid_profile(current) or not isinstance(completed, list) or not all(map(match_id, completed)):
                raise ValueError('Invalid progress data')
        else:
            prior = stars()
            current = dict(revision=0, stars=dict.fromkeys(prior, 1), stats={}, awards={},
                           wins=prior, skills=[], streak=0)
            completed = []
        if update is None:
            return current, 200
        if (not isinstance(update, dict) or update.keys() != {'profile', 'match', 'finished'}
                or type(update['finished']) is not bool or not valid_profile(update['profile'])
                or (update['finished'] or update['match'] is not None) and not match_id(update['match'])):
            raise ValueError('Invalid progress update')
        # A lost response or a second finish from the same save must not count twice.
        if update['match'] in completed:
            return current, 200
        new = update['profile']
        if new['revision'] != current['revision'] + 1:
            return current, 409
        if update['finished']:
            completed.append(update['match'])
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.' + uuid4().hex + '.tmp')
        try:
            with tmp.open('x', encoding='utf-8') as stream:
                json.dump(dict(profile=new, completed=completed), stream, separators=(',', ':'))
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
        return new, 200


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    lan = LanService(GAME)

    def log_request(self, code='-', size='-'):
        if self.path != '/lan/host/sync':
            super().log_request(code, size)

    def reply(self,data,code=200,mime='application/json'):
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path.startswith('/assets/'):
            return serve_graphic(self)
        if self.path.startswith('/sounds/'):
            return serve_sound(self, root / 'sounds')
        if self.path.startswith('/games') or self.path in ('/progress', '/career'):
            if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):return self.send_error(403)
            try:
                if self.path=='/career':result=career()[0]
                elif self.path=='/progress':result=stars()
                elif self.path=='/games':result=list_games()
                elif self.path=='/games/recent':result=list_games(recent=True)
                elif self.path.startswith('/games/recent/'):result=read_recent(self.path[len('/games/recent/'):])[0]
                elif self.path.startswith('/games/'):result=read_game(unquote(self.path[7:]))
                else:return self.send_error(404)
                return self.reply(json.dumps(result).encode())
            except (ValueError,OSError,RecursionError):return self.send_error(404)
        if self.path not in ('/','/fortune-chess.html'):return self.send_error(404)
        self.reply(game_html(),200,'text/html')
    def choose_reply(self):
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 16383:
                raise ValueError()
            data = json.loads(self.rfile.read(size))
        except (ValueError, RecursionError):
            return self.reply(b'{"error":"invalid_request"}', 400)
        try:
            answer = choose(data)
        except InvalidChoice:
            return self.reply(b'{"error":"invalid_request"}', 400)
        except BotBusy:
            return self.reply(b'{"error":"bot_busy"}', 429)
        except (FutureTimeout, TimeoutError):
            log.warning('Bot deadline exceeded', exc_info=True)
            return self.reply(b'{"error":"bot_timeout"}', 504)
        except (InferenceError, BotUnavailable, chess.engine.EngineError, ImportError, OSError) as exc:
            log.exception('Bot unavailable')
            error = 'inference_failed' if isinstance(exc, InferenceError) else 'bot_unavailable'
            return self.reply(json.dumps(dict(error=error)).encode(), 503)
        except Exception:
            log.exception('Unexpected bot error')
            return self.reply(b'{"error":"internal_error"}', 500)
        return self.reply(json.dumps(answer).encode())

    def do_POST(self):
        host='127.0.0.1:'+str(self.server.server_port)
        if self.path.startswith('/lan/host/'):
            if self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host:
                return self.send_error(403)
            action = self.path.rsplit('/', 1)[1]
            try:
                limit = SNAPSHOT_LIMIT if action == 'commit' else COMMAND_LIMIT
                body = self.lan.request(action, lan_json(self, limit))
                return self.reply(json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode())
            except LanError as exc:
                return self.reply(json.dumps({'error': str(exc)}).encode(), exc.status)
        if self.path == '/career':
            if self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host:
                return self.send_error(403)
            try:
                profile, status = career(lan_json(self, 65536))
                return self.reply(json.dumps(profile).encode(), status)
            except LanError as exc:
                return self.reply(b'{}', exc.status)
            except (ValueError, RecursionError, TypeError, KeyError):
                return self.reply(b'{}', 400)
            except OSError:
                return self.reply(b'{}', 503)
        if self.path not in ('/choose','/games','/games/recent','/games/manual','/dialogue','/progress') or self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host or self.headers.get_content_type()!='application/json':return self.send_error(403)
        if self.path == '/choose':
            return self.choose_reply()
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=(LIMIT if self.path.startswith('/games') else DIALOGUE_LIMIT if self.path=='/dialogue' else 16383):raise ValueError('Bad size')
            handler = {'/games': save_game, '/games/recent': checkpoint,
                       '/games/manual': lambda r: checkpoint(r, permanent=True), '/dialogue': save_dialogue, '/progress': stars}
            self.reply(json.dumps(handler[self.path](json.loads(self.rfile.read(n)))).encode())
        except Exception as e:self.reply(json.dumps(dict(error=str(e))).encode(),503)
def smoke_test():
    # Runs inside the built executable on each runner, without opening a GUI.
    game_version()
    registered_files(GAME)
    if not json.loads((root / 'dialogue-defaults.json').read_text(encoding='utf-8'))['scenes']:
        raise RuntimeError('Empty dialogue collection')
    if set(BOOKS) != set(MAIA3):
        raise RuntimeError('Missing opening pool for a Maia-3 opponent')
    if len(list(chess.Board().legal_moves)) != 20:
        raise RuntimeError('Chess engine import failed')
    if FROZEN and DATA == root:
        raise RuntimeError('Unsafe data directory')
    if FROZEN or BOOK_DIR.is_dir():
        board = chess.Board()
        legal = [m.uci() for m in board.legal_moves]
        for rating in BOOKS:
            with open_book(BOOK_DIR / BOOKS[rating][0]) as book:
                if len({entry.move for entry in book.find_all(board)}) < 2:
                    raise RuntimeError(f'No opening variety for Maia {rating}')
            result = choose(dict(fen=board.fen(), moves=legal, rating=rating, bookUntil=7))
            if result.get('source') != 'book' or result.get('move') not in legal:
                raise RuntimeError(f'Opening book failed for Maia {rating}')
    if FROZEN:
        # Test the same subprocess and model paths used by live games.
        board = chess.Board()
        legal = [m.uci() for m in board.legal_moves]
        for rating in (*MAIA3, WARLORD):
            result = choose(dict(fen=board.fen(), moves=legal, rating=rating))
            if result.get('move') not in legal:
                raise RuntimeError(f'Bundled opponent {rating} failed to play a legal move')

if __name__=='__main__':
    if '--version' in sys.argv:
        print(game_version())
    elif '--smoke-test' in sys.argv:
        try:
            smoke_test()
        finally:
            warlord.shutdown()
    else:
        directory()
        with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
            if '--desktop' in sys.argv:
                from desktop_host import serve
                serve(server, Handler.lan, warlord)
            elif FROZEN:
                sys.exit('Open Fortune Chess to start the game.')
            else:
                # Optional browser development server.
                import webbrowser
                url = f'http://127.0.0.1:{server.server_port}'
                print(url, flush=True)
                webbrowser.open(url)
                try:
                    server.serve_forever()
                finally:
                    Handler.lan.close()
                    warlord.shutdown()
