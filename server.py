import sys,json,os,threading,webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'vendor'))
import chess,chess.engine,chess.polyglot
from opening_books import BOOK_DIR, BOOKS
from bot_models import MAIA3, WARLORD, maia3_move
import random
import shutil
import subprocess
from lan import COMMAND_LIMIT, SNAPSHOT_LIMIT, LanError, LanService, lan_json
from sound_files import serve_sound, with_sound_files
from game_version import game_version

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

lock=threading.Lock()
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
        raise RuntimeError('Stockfish returned no usable moves')
    best = max(scores.values())
    if best.is_mate():
        # Mate distances are not centipawns. Keep the fastest win or longest defense.
        choices = [move for move, score in scores.items() if score == best]
    else:
        choices = [move for move, score in scores.items()
                   if not score.is_mate() and best.score() - score.score() <= 30]
    return random.choice(choices)


def choose(data):
    rating = data.get('rating', 1500)
    if rating == 'lc0':  # Legacy v1.4.0 clients and saves.
        rating = WARLORD
    if rating != WARLORD and (type(rating) is not int or rating not in MAIA3):
        raise ValueError('Unsupported bot')
    board=chess.Board(data['fen'], chess960=data.get('chess960') is True)
    if not model_compatible(board): return dict(fallback=True, reason="position")
    allowed=set(data['moves'])
    moves=[m for m in board.legal_moves if m.uci() in allowed]
    if not moves:return dict(fallback=True)
    # Full moves are inclusive for either colour. Older clients opt out.
    until = data.get('bookUntil')
    if rating != WARLORD and not board.chess960 and type(until) is int and 3 <= until <= 7 and board.fullmove_number <= until:
        try:
            with chess.polyglot.open_reader(BOOK_DIR / BOOKS[rating][0]) as book:
                blocked = set(board.legal_moves).difference(moves)
                entry = book.weighted_choice(board, exclude_moves=blocked)
                return dict(move=entry.move.uci(), source='book')
        except (IndexError, OSError, ValueError):
            # No eligible line, or an absent/unreadable book. Ask Maia as usual.
            pass
    if rating in MAIA3:
        with lock:
            return dict(move=maia3_move(board, moves, rating).uci())
    if not stockfish_material(board):
        return dict(fallback=True, reason='position')
    launch = {'creationflags': subprocess.CREATE_NO_WINDOW} if sys.platform == 'win32' else {}
    with lock, chess.engine.SimpleEngine.popen_uci([stockfish_command()], timeout=20, **launch) as engine:
        if engine.id.get('name') != 'Stockfish 19':
            raise RuntimeError('Warlord requires Stockfish 19')
        engine.configure({'Threads': 1, 'Hash': 64})
        lines = engine.analyse(board, chess.engine.Limit(time=1.0),
                               multipv=min(3, len(moves)), root_moves=moves,
                               info=chess.engine.INFO_SCORE | chess.engine.INFO_PV)
        return dict(move=warlord_move(board, moves, lines).uci())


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
    if not isinstance(record,dict) or record.get('version') not in (1,2,3,4):
        raise ValueError('Unsupported game record')
    if not isinstance(record.get('board'),list) or len(record['board'])!=64 or not isinstance(record.get('events'),list) or not isinstance(record.get('loadouts'),dict):
        raise ValueError('Invalid game record')
    return record

def read_game(name):
    if not name.endswith('.json') or name.startswith('.') or Path(name).name!=name or '\\' in name:
        raise ValueError('Invalid name')
    path=directory()/name
    if not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size>LIMIT:
        raise ValueError('Invalid file')
    with os.fdopen(os.open(path,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0)),'rb') as f:
        return validate(json.load(f))

def save_game(record):
    validate(record)
    now=datetime.now(timezone.utc)
    name=now.strftime('%Y-%m-%d_%H-%M-%S_')+uuid4().hex[:10]+'.json'
    path=directory()/name
    raw=json.dumps(record,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    if len(raw)>LIMIT:raise ValueError('Game too large')
    temp=path.with_suffix('.tmp')
    with temp.open('xb') as f:f.write(raw)
    temp.rename(path)
    return {'name':name}

def list_games():
    games=[]
    for path in directory().glob('*.json'):
        try:
            data=read_game(path.name)
            games.append(dict(name=path.name,time=path.stat().st_mtime*1000,
                              bot=data.get('bot'),rating=data.get('rating',1500),winner=data.get('winner'),
                              chess960=data.get('chess960'),fortune=data.get('fortune',False),ply=data.get('ply',0)))
        except (OSError,ValueError,RecursionError):continue
    return sorted(games,key=lambda g:g['time'],reverse=True)

# The launcher picks a new port each time, so browser storage alone is
# insufficient. Each difficulty has eight stars, independent of the save files.
progress_lock = threading.Lock()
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

def save_dialogue(data):
    if not isinstance(data,dict) or data.get('format')!='fortune-dialogue' or data.get('version')!=1 or not isinstance(data.get('scenes'),dict):
        raise ValueError('Invalid dialogue')
    for code, scenes in data['scenes'].items():
        if code not in ('zh', 'en', 'es', 'fr', 'de', 'ru', 'ja', 'ko', 'hi', 'tl', 'ar', 'fa', 'sw') or not isinstance(scenes,dict):
            raise ValueError('Invalid language')
        for key, lines in scenes.items():
            if not key.isalpha() or not isinstance(lines,list) or not 1<=len(lines)<=100:
                raise ValueError('Invalid scene')
            for row in lines:
                if not isinstance(row,dict) or set(row)-{'closing'}!={'first','second','narration','weight'} or type(row['weight'])!=int or not 0<=row['weight']<=100:
                    raise ValueError('Invalid exchange')
                if not isinstance(row.get('closing',''),str) or len(row.get('closing',''))>600:
                    raise ValueError('Invalid closing line')
                if any(not isinstance(row[k],str) or len(row[k])>600 or (k!='narration' and not row[k].strip()) for k in ('first','second','narration')):
                    raise ValueError('Invalid lines')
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
    html=with_sound_files((root/'fortune-chess.html').read_bytes(), root / 'sounds')
    if not DIALOGUE_FILE.exists():return html
    try:
        if DIALOGUE_FILE.is_symlink() or not DIALOGUE_FILE.is_file() or DIALOGUE_FILE.stat().st_size>DIALOGUE_LIMIT:
            raise ValueError()
        raw=DIALOGUE_FILE.read_text(encoding='utf-8')
    except (OSError,ValueError):
        raw='invalid'
    literal=json.dumps(raw,ensure_ascii=True).replace('<',r'\u003c').encode()
    return html.replace(b'const INITIAL_EDITS=null;',b'const INITIAL_EDITS='+literal+b';',1)

class Handler(BaseHTTPRequestHandler):
    lan = LanService(root / "fortune-chess.html")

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
        if self.path.startswith('/sounds/'):
            return serve_sound(self, root / 'sounds')
        if self.path.startswith('/games') or self.path == '/progress':
            if self.headers.get('Host')!='127.0.0.1:'+str(self.server.server_port):return self.send_error(403)
            try:
                if self.path=='/progress':result=stars()
                elif self.path=='/games':result=list_games()
                elif self.path.startswith('/games/'):result=read_game(unquote(self.path[7:]))
                else:return self.send_error(404)
                return self.reply(json.dumps(result).encode())
            except (ValueError,OSError,RecursionError):return self.send_error(404)
        if self.path not in ('/','/fortune-chess.html'):return self.send_error(404)
        self.reply(game_html(),200,'text/html')
    def do_POST(self):
        host='127.0.0.1:'+str(self.server.server_port)
        if self.path.startswith('/lan/host/'):
            if self.headers.get('Host') != host or self.headers.get('Origin') != 'http://' + host:
                return self.send_error(403)
            action = self.path.rsplit('/', 1)[1]
            try:
                limit = SNAPSHOT_LIMIT if action == 'commit' else COMMAND_LIMIT
                body = self.lan.request(action, lan_json(self, limit))
                return self.reply(json.dumps(body).encode())
            except LanError as exc:
                return self.reply(json.dumps({'error': str(exc)}).encode(), exc.status)
        if self.path not in ('/choose','/games','/dialogue','/progress') or self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host or self.headers.get_content_type()!='application/json':return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=(LIMIT if self.path=='/games' else DIALOGUE_LIMIT if self.path=='/dialogue' else 16383):raise ValueError('Bad size')
            handler = {'/games': save_game, '/dialogue': save_dialogue, '/progress': stars, '/choose': choose}
            self.reply(json.dumps(handler[self.path](json.loads(self.rfile.read(n)))).encode())
        except Exception as e:self.reply(json.dumps(dict(error=str(e))).encode(),503)
def smoke_test():
    # Runs inside the built executable on each runner, without opening a GUI.
    if FROZEN:
        import tkinter.ttk
    game_version()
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
            with chess.polyglot.open_reader(BOOK_DIR / BOOKS[rating][0]) as book:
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

def desktop():
    import tkinter as tk
    from tkinter import ttk, messagebox
    window = tk.Tk()
    window.title('Fortune Chess v' + game_version())
    window.resizable(False, False)
    try:
        directory()
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    except OSError as exc:
        messagebox.showerror('Fortune Chess', str(exc))
        window.destroy()
        return
    url = f'http://127.0.0.1:{httpd.server_port}'
    panel = ttk.Frame(window, padding=22)
    panel.grid()
    ttk.Label(panel, text='Fortune Chess', font=('Georgia', 22)).grid(columnspan=2, sticky='w')
    ttk.Label(panel, text='Keep this window open while you play.').grid(columnspan=2, sticky='w', pady=(6, 3))
    address = ttk.Entry(panel, width=40)
    address.insert(0, url)
    address.configure(state='readonly')
    address.grid(columnspan=2, sticky='ew', pady=8)
    ttk.Button(panel, text='Open game', command=lambda: webbrowser.open(url)).grid(row=3, column=0, sticky='ew')
    ttk.Button(panel, text='Quit', command=window.destroy).grid(row=3, column=1, sticky='ew')
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        window.after(200, lambda: webbrowser.open(url))
        window.mainloop()
    finally:
        Handler.lan.close()
        httpd.shutdown()
        httpd.server_close()
        thread.join()

if __name__=='__main__':
    if FROZEN:
        # Windowed PyInstaller apps have no stdout/stderr for HTTP and UCI logs.
        if sys.stderr is None:
            sys.stderr = open(os.devnull, 'w')
        if sys.stdout is None:
            sys.stdout = open(os.devnull, 'w')
    if '--version' in sys.argv:
        print(game_version())
        sys.exit(0)
    if '--smoke-test' in sys.argv:
        smoke_test()
        sys.exit(0)
    if FROZEN:
        desktop()
        sys.exit(0)
    directory()
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    url='http://127.0.0.1:'+str(server.server_port)
    print(url,flush=True)
    webbrowser.open(url)
    try:
        server.serve_forever()
    finally:
        Handler.lan.close()
        server.server_close()
