"""Versioned LAN transport for a single, two-seat Fortune Chess room.

The host browser owns the game's rules and dice. This service owns seats,
revisions and delivery. A future hosted authority can implement the same API.
"""
import ipaddress
import json
import secrets
import socket
import threading
from time import monotonic
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from socketserver import TCPServer
from graphics import serve_graphic
from sound_files import serve_sound, with_sound_files

VERSION = 2
SNAPSHOT_LIMIT = 32 * 1024 * 1024
COMMAND_LIMIT = 2048
LOCAL_NETWORKS = tuple(map(ipaddress.ip_network, (
    '10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '169.254.0.0/16', '127.0.0.0/8'
)))


def local_address(value):
    try:
        address = ipaddress.IPv4Address(value)
        return any(address in network for network in LOCAL_NETWORKS)
    except ipaddress.AddressValueError:
        return False


def host_addresses():
    addresses = set()
    # UDP connect consults the routing table without sending a packet.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        try:
            sock.connect(('192.0.2.1', 9))
            addresses.add(sock.getsockname()[0])
        except OSError:
            pass
    # A default route (often a VPN) may coexist with several LAN adapters.
    try:
        addresses.update(info[4][0] for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET))
    except OSError:
        pass
    return sorted(a for a in addresses if local_address(a) and not ipaddress.ip_address(a).is_loopback)


class LanError(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.status = status


def token_matches(actual, expected):
    return isinstance(actual, str) and actual.isascii() and secrets.compare_digest(actual, expected)


def command_from(value):
    if not isinstance(value, dict):
        raise LanError('invalid')
    if value == {'type': 'skip'}:
        return value
    if set(value) != {'type', 'from', 'to', 'promotion'} or value['type'] != 'move':
        raise LanError('invalid')
    if any(type(value[key]) is not int or not 0 <= value[key] < 64 for key in ('from', 'to')):
        raise LanError('invalid')
    if value['promotion'] not in ('q', 'r', 'b', 'n'):
        raise LanError('invalid')
    return value


SKILLS = {'brave', 'inspire', 'brutal', 'terrifying', 'prophet', 'swift', 'eloquent'}


HISTORY = ('frames', 'commands', 'events')


def square(value):
    return type(value) is int and 0 <= value < 64


def valid_action(action, nested=False):
    if action is None:
        return True
    if not isinstance(action, dict) or not square(action.get('from')) or not square(action.get('to')):
        return False
    castle = action.get('castle')
    if castle is not None and (not isinstance(castle, dict) or
                               not all(square(castle.get(k)) for k in ('rookFrom', 'rookTo'))):
        return False
    return (all(square(action[k]) for k in ('home', 'victim') if k in action)
            and ('interrupted' not in action or not nested and valid_action(action['interrupted'], True)))


def validate_frame(frame, state, previous):
    # Structural checks only. The browser remains authoritative for moves and dice.
    board = frame.get('board')
    ply = frame.get('ply')
    if (not isinstance(board, list) or len(board) != 64 or type(ply) is not int
            or ply != ((previous['ply'] + (0 if frame.get('pending') else 1)) if previous else 0)
            or type(frame.get('end')) is not int or frame['end'] != len(state['events'])
            or type(frame.get('chess960')) is not type(state.get('chess960'))
            or frame.get('chess960') != state.get('chess960')
            or not valid_action(frame.get('action')) or not valid_action(frame.get('lastMove'))):
        raise LanError('snapshot')
    ids = set()
    for i, piece in enumerate(board):
        if piece is None:
            continue
        if (not isinstance(piece, dict) or not isinstance(piece.get('id'), str)
                or not piece['id'].strip() or len(piece['id']) > 64 or piece['id'] in ids
                or piece.get('type') not in tuple('kqrbnp') or piece.get('color') not in ('b', 'w')
                or not isinstance(piece.get('skill'), str) or piece['skill'] not in SKILLS
                or not square(piece.get('home')) or type(piece.get('moved')) is not bool
                or not piece['moved'] and piece['type'] in ('k', 'r') and piece['home'] != i
                or type(piece.get('brutalUntil')) is not int or not -1 <= piece['brutalUntil'] <= ply):
            raise LanError('snapshot')
        ids.add(piece['id'])
    key = f"{len(state['commands'])}/{ply}/{str(bool(frame.get('pending'))).lower()}"
    if not ids or len(ids) > 32 or frame.get('key') != key:
        raise LanError('snapshot')
    pending = frame.get('pending')
    if pending is not None:
        if (not previous or previous.get('pending') or not isinstance(pending, dict)
                or not all(square(pending.get(k)) for k in ('a', 'b', 'victimIndex'))
                or pending.get('promotion') not in ('q', 'r', 'b', 'n')):
            raise LanError('snapshot')
        if not state['commands'] or any(pending[k] != state['commands'][-1].get(k)
                                        for k in ('a', 'b', 'promotion')):
            raise LanError('snapshot')
        attacker, victim = board[pending['a']], board[pending['victimIndex']]
        if (not attacker or not victim or attacker['id'] != pending.get('attackerId')
                or victim['id'] != pending.get('pieceId') or victim['skill'] != 'swift'
                or victim['color'] != frame['turn'] or attacker['color'] == frame['turn']):
            raise LanError('snapshot')
    ep = frame.get('ep')
    if ep is not None and (not isinstance(ep, dict) or not square(ep.get('pawn'))
                           or not square(ep.get('target')) or ep.get('color') not in ('w', 'b')):
        raise LanError('snapshot')
    if ep is not None:
        index = ep['pawn']
        pawn, move = board[index], frame.get('lastMove')
        start = 2 * ep['target'] - index
        if (not previous or not pawn or pawn['type'] != 'p' or pawn['color'] != ep['color']
                or not pawn['moved'] or board[ep['target']] or not move or move['from'] != start
                or move['to'] != index or abs(start - index) != 16 or not square(start)
                or (index // 8, ep['target'] - index) != ((4, 8) if ep['color'] == 'w' else (3, -8))
                or (previous.get('ep') != ep if pending else
                    (previous['board'][start] or {}).get('id') != pawn['id'])):
            raise LanError('snapshot')
    if not isinstance(frame.get('fx'), list):
        raise LanError('snapshot')
    for effect in frame['fx']:
        if (not isinstance(effect, dict) or not square(effect.get('i')) or not square(effect.get('at'))
                or not isinstance(effect.get('name'), str) or not isinstance(effect.get('k'), str)
                or effect['k'] not in SKILLS | {'fear', 'scare', 'surrender'}):
            raise LanError('snapshot')


def append_history(state, old, incremental):
    """Accept an opening, one new frame or an unchanged acknowledgement."""
    if any(not isinstance(state.get(k), list) for k in HISTORY):
        raise LanError('snapshot')
    if incremental and not old:
        raise LanError('stale', 409)
    tail = dict(state)
    full = dict(state)
    for key in HISTORY:
        prior = old[key] if old else []
        if incremental:
            full[key] = prior + tail[key]
        elif old:
            if state[key][:len(prior)] != prior:
                raise LanError('snapshot')
            tail[key] = state[key][len(prior):]
    if (not full['frames'] or len(tail['frames']) > 1 or len(tail['commands']) > 1
            or any(not isinstance(e, dict) or not isinstance(e.get('type'), str) for e in tail['events'])):
        raise LanError('snapshot')
    last = full['frames'][-1]
    if (not isinstance(last, dict) or any(k not in full or k not in last or last[k] != full[k]
            for k in ('board', 'turn', 'winner', 'ply', 'pending', 'ep', 'action', 'lastMove'))):
        raise LanError('snapshot')
    if type(full.get('ply')) is not int:
        raise LanError('snapshot')
    for c in tail['commands']:
        if (not isinstance(c, dict) or not square(c.get('a')) or not square(c.get('b'))
                or c['a'] == c['b'] or c.get('promotion') not in ('q', 'r', 'b', 'n')
                or not old or c.get('interrupt') is not bool(old['pending'])):
            raise LanError('snapshot')
    if tail['frames']:
        validate_frame(last, full, old)
    elif tail['events'] or tail['commands']:
        raise LanError('snapshot')
    return full, tail


class Room:
    def __init__(self, *, seconds=0, fortune=False, chess960=None):
        if (type(seconds) is not int or (seconds != 0 and not 15 <= seconds <= 600)
                or type(fortune) is not bool
                or (chess960 is not None and (type(chess960) is not int or not 0 <= chess960 < 960))):
            raise LanError('invalid')
        self.seconds = seconds
        self.fortune = fortune
        self.chess960 = chess960
        self.loadouts = {}
        self.offer = None
        self.deadline = None
        self.bonk = None
        self.host = secrets.token_urlsafe(24)
        self.invite = secrets.token_urlsafe(24)
        self.guest = None
        self.state = self.delta = None
        self.history_bytes = 0
        self.seen = {}
        self.controllers = {}
        self.previous_client = {}
        self.duplicate_until = {}
        self.pending = None
        self.revision = 0
        self.lock = threading.Lock()

    def _setup(self, color):
        result = dict(fortune=self.fortune, chess960=self.chess960, own=self.loadouts.get(color))
        # The host needs both sets to deal the board, but only after locking in.
        if color == 'w' and len(self.loadouts) == 2:
            result['loadouts'] = self.loadouts.copy()
        return result

    def _choose(self, color, skills):
        if self.state or self.fortune:
            raise LanError('turn', 409)
        if (not isinstance(skills, dict) or set(skills) != set('kqrbnp')
                or not all(isinstance(v, str) and v in SKILLS for v in skills.values())):
            raise LanError('invalid')
        if color in self.loadouts and self.loadouts[color] != skills:
            raise LanError('locked', 409)
        self.loadouts[color] = skills.copy()
        return {'ready': True}

    def _finish(self, winner, **reason):
        # Published histories can still be in flight on a different HTTP thread.
        # Copy only the changed path, never mutate an earlier revision.
        frames = self.state['frames'].copy()
        event = dict(type='end', winner=winner, reason='resigned' if 'resigned' in reason else 'agreed')
        if 'resigned' in reason:
            event['color'] = reason['resigned']
        events = [*self.state['events'], event]
        frames[-1] = dict(frames[-1], winner=winner, end=len(events))
        self.state = dict(self.state, frames=frames, events=events, winner=winner, **reason)
        self.delta = None
        self.revision += 1
        self.deadline = self.offer = None

    def _draw(self, color, decision):
        if decision == 'offer' and not self.offer:
            self.offer = color
        elif decision in ('accept', 'decline') and self.offer and color != self.offer:
            self.offer = None
            if decision == 'accept':
                self._finish('draw', agreed=True)
        else:
            raise LanError('stale', 409)
        return {'offer': self.offer}

    def _commit(self, state, now, incremental=False):
        if (not isinstance(state, dict) or type(state.get('version')) is not int or state['version'] != 5 or state.get('bot') != ''
                or state.get('turn') not in ('w', 'b') or 'winner' not in state
                or state['winner'] not in (None, 'w', 'b', 'draw') or state.get('editions') != {}
                or state.get('agreed') is not False or state.get('resigned') is not None):
            raise LanError('snapshot')
        if self.state and (self.state['winner'] or not self.pending):
            raise LanError('turn', 409)
        if (type(state.get('storySeed')) is not int or not 0 <= state['storySeed'] <= 65535
                or self.state and self.state['storySeed'] != state['storySeed']):
            raise LanError('snapshot')
        if (not self.guest or state.get('fortune') is not self.fortune
                or type(state.get('chess960')) is not type(self.chess960)
                or state.get('chess960') != self.chess960
                or not self.fortune and len(self.loadouts) != 2
                or state.get('loadouts') != ({'w': {}, 'b': {}} if self.fortune else self.loadouts)):
            raise LanError('setup', 409)
        state, tail = append_history(state, self.state, incremental)
        if tail['frames']:
            expected = self.pending and self.pending['type'] == 'move'
            if bool(tail['commands']) != bool(expected):
                raise LanError('snapshot')
            if expected:
                command = tail['commands'][0]
                if any(command[k] != self.pending[v] for k, v in
                       [('a', 'from'), ('b', 'to'), ('promotion', 'promotion')]):
                    raise LanError('snapshot')
            if self.pending and self.pending['type'] == 'timeout' and (
                    not tail['events'] or tail['events'][0] != {'type':'timeout','color':self.state['turn']}):
                raise LanError('snapshot')
        elif self.pending['type'] == 'timeout':
            raise LanError('snapshot')
        # Keep the full reconnect payload bounded even when each transfer is small.
        def size(value):
            try:
                return len(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode())
            except (ValueError, RecursionError) as exc:
                raise LanError('snapshot') from exc
        history_bytes = self.history_bytes + sum(size(v) + 1 for k in HISTORY for v in tail[k])
        if history_bytes + size({**tail, **dict.fromkeys(HISTORY, [])}) > SNAPSHOT_LIMIT:
            raise LanError('size', 413)
        self.history_bytes = history_bytes
        self.delta = tail if self.state else None
        # An illegal intent is acknowledged with the unchanged position.
        # It must not buy extra time or cancel an outstanding draw offer.
        advanced = not self.state or any(self.state.get(k) != state.get(k) for k in ('turn', 'ply', 'pending'))
        if advanced or state['winner']:
            if (self.state and self.offer != self.state['turn']) or state['winner']:
                self.offer = None
            self.deadline = now + self.seconds if self.seconds and not state['winner'] else None
        self.state = state
        self.pending = None
        self.revision += 1
        return {'revision': self.revision}

    def request(self, seat, action, data):
        with self.lock:
            return self._request(seat, action, data)

    def _request(self, seat, action, data):
        if type(data.get('protocol')) is not int or data['protocol'] != VERSION:
            raise LanError('protocol', 409)
        if seat == 'guest' and action == 'join':
            if not token_matches(data.get('token'), self.invite):
                raise LanError('invite', 403)
            # A client-generated seat key makes join safe to retry after a lost reply.
            key = data.get('key')
            if not isinstance(key, str) or len(key) != 64 or any(c not in '0123456789abcdef' for c in key):
                raise LanError('invalid')
            if self.guest and not token_matches(key, self.guest):
                raise LanError('full', 409)
            self.guest = key
            self.seen['b'] = monotonic()
            return {'joined': True}
        secret = self.host if seat == 'host' else self.guest
        if not secret or not token_matches(data.get('token'), secret):
            raise LanError('seat', 403)
        now = monotonic()
        color = 'w' if seat == 'host' else 'b'
        peer = 'b' if color == 'w' else 'w'
        client = data.get('client')
        if isinstance(client, str) and 0 < len(client) <= 64:
            # A single change is a normal refresh. Warn only when a previous
            # controller returns while its replacement is still active.
            current = self.controllers.get(color)
            if current != client:
                if self.previous_client.get(color) == client and now - self.seen[color] < 6:
                    self.duplicate_until[color] = now + 6
                self.previous_client[color] = current
                self.controllers[color] = client
        self.seen[color] = now
        # The room serializes expiry and move receipt. An intent received in
        # time stays valid while the host resolves dice rolls or reconnects.
        if self.deadline is not None and now >= self.deadline and not self.pending:
            self.pending = {'type': 'timeout'}
            self.bonk = {'id': self.revision, 'color': self.state['turn']}
        if action == 'sync':
            if 'revision' in data and type(data['revision']) is not int:
                raise LanError('invalid')
            result = {'protocol': VERSION, 'revision': self.revision, 'joined': self.guest is not None}
            result.update(seconds=self.seconds, offer=self.offer, bonk=self.bonk,
                          remaining=max(0, self.deadline - now) if self.deadline is not None else None)
            if self.state is None:
                result['setup'] = self._setup(color)
            result.update(peerOnline=peer in self.seen and now - self.seen[peer] < 6,
                          duplicate=self.duplicate_until.get(color, 0) > now, canAppend=True)
            if data.get('revision') != self.revision:
                if data.get('append') is True and self.delta and data.get('revision') == self.revision - 1:
                    result['delta'] = self.delta
                else:
                    result['state'] = self.state
            result['pending'] = self.pending if seat == 'host' else self.pending is not None
            return result
        if action == 'close' and seat == 'host':
            return {'closed': True}

        if type(data.get('revision')) is not int or data['revision'] != self.revision:
            raise LanError('stale', 409)
        if action == 'skills':
            return self._choose(color, data.get('skills'))
        if action in ('draw', 'resign'):
            if not self.state or self.state['winner'] or self.pending:
                raise LanError('turn', 409)
            if action == 'resign':
                self._finish('b' if color == 'w' else 'w', resigned=color)
                return {'revision': self.revision}
            return self._draw(color, data.get('decision'))
        if action == 'action':
            command = command_from(data.get('command'))
            if self.state is None or self.state['turn'] != color or self.state['winner']:
                raise LanError('turn', 409)
            if self.pending is not None and self.pending != command:
                raise LanError('pending', 409)
            self.pending = command
            return {'queued': True}
        if seat == 'host' and action == 'commit':
            return self._commit(data.get('state'), now, data.get('append') is True)
        raise LanError('missing', 404)


def lan_json(handler, limit):
    if handler.headers.get_content_type() != 'application/json':
        raise LanError('invalid', 415)
    try:
        size = int(handler.headers.get('Content-Length', 0))
        if not 0 < size <= limit:
            raise LanError('size', 413)
        raw = handler.rfile.read(size)
        if len(raw) != size:
            raise LanError('invalid')
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise LanError('invalid')
        return data
    except (ValueError, RecursionError) as exc:
        raise LanError('invalid') from exc


def reply(handler, data, status=200, mime='application/json'):
    if not isinstance(data, bytes):
        data = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    handler.send_response(status)
    handler.send_header('Content-Type', mime)
    handler.send_header('Cache-Control', 'no-store')
    handler.send_header('Referrer-Policy', 'no-referrer')
    handler.send_header('X-Content-Type-Options', 'nosniff')
    handler.send_header('Content-Length', str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class GuestHandler(BaseHTTPRequestHandler):
    timeout = 5

    def _host(self):
        host = self.headers.get('Host', '')
        name, _, port = host.rpartition(':')
        if not local_address(self.client_address[0]) or not local_address(name) or port != str(self.server.server_port):
            raise LanError('origin', 403)
        return host

    def do_GET(self):
        try:
            self._host()
            if self.path.startswith('/assets/'):
                return serve_graphic(self)
            sounds = self.server.html_path.parent / 'sounds'
            if self.path.startswith('/sounds/'):
                return serve_sound(self, sounds)
            if self.path != '/':
                raise LanError('missing', 404)
            html = with_sound_files(self.server.html_path.read_bytes(), sounds)
            reply(self, html.replace(b'const LAN_GUEST=false;', b'const LAN_GUEST=true;', 1),
                  mime='text/html; charset=utf-8')
        except LanError as exc:
            reply(self, {'error': str(exc)}, exc.status)

    def do_POST(self):
        try:
            host = self._host()
            if self.headers.get('Origin') != 'http://' + host:
                raise LanError('origin', 403)
            if self.path not in ('/lan/join', '/lan/sync', '/lan/action', '/lan/skills', '/lan/draw', '/lan/resign'):
                raise LanError('missing', 404)
            data = lan_json(self, COMMAND_LIMIT)
            reply(self, self.server.room.request('guest', self.path.rsplit('/', 1)[1], data))
        except LanError as exc:
            reply(self, {'error': str(exc)}, exc.status)

    def log_message(self, fmt, *args):
        # Polling would otherwise fill the launcher's log.
        pass


class BoundedServer(ThreadingHTTPServer):
    # Admission happens before allocating a handler thread. The launcher and
    # guest listener have independent pools so one cannot exhaust the other.
    def __init__(self, *args, **kwargs):
        self.slots = threading.BoundedSemaphore(24)
        super().__init__(*args, **kwargs)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class GuestServer(BoundedServer):
    def server_bind(self):
        # HTTPServer resolves a host name during bind. The guest listener
        # advertises a numeric address and needs no reverse DNS lookup.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address


class LanService:
    def __init__(self, html_path):
        self.html_path = html_path
        self.server = None
        self.lock = threading.Lock()

    def request(self, action, data):
        with self.lock:
            if action == 'start':
                if type(data.get('protocol')) is not int or data['protocol'] != VERSION:
                    raise LanError('protocol', 409)
                key = data.get('key')
                if key is not None and (not isinstance(key, str) or len(key) != 64
                                        or any(c not in '0123456789abcdef' for c in key)):
                    raise LanError('invalid')
                if self.server:
                    if key and token_matches(key, self.server.start_key or ''):
                        return self.server.credentials
                    raise LanError('active', 409)
                room = Room(seconds=data.get('seconds', 0), fortune=data.get('fortune', False),
                            chess960=data.get('chess960'))
                addresses = host_addresses()
                if not addresses:
                    raise LanError('network', 409)
                try:
                    server = GuestServer(('0.0.0.0', 0), GuestHandler)
                except OSError as exc:
                    raise LanError('network', 409) from exc
                server.html_path = self.html_path
                server.room = room
                threading.Thread(target=server.serve_forever, daemon=True).start()
                self.server = server
                invites = [f'http://{ip}:{server.server_port}/#invite={server.room.invite}' for ip in addresses]
                server.start_key = key
                server.credentials = {'token': room.host, 'invites': invites,
                                      'chess960': room.chess960, 'fortune': room.fortune}
                return server.credentials
            if not self.server:
                raise LanError('closed', 404)
            result = self.server.room.request('host', action, data)
            if action == 'close':
                self._stop()
            return result

    def _stop(self):
        server, self.server = self.server, None
        if server:
            server.shutdown()
            server.server_close()

    def close(self):
        with self.lock:
            self._stop()
