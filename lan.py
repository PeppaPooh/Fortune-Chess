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
from sound_files import serve_sound, with_sound_files

VERSION = 1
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
    if not any(local_address(ip) and not ipaddress.ip_address(ip).is_loopback for ip in addresses):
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
        self.state = None
        self.pending = None
        self.revision = 0
        self.lock = threading.Lock()

    def _setup(self, color):
        result = dict(fortune=self.fortune, chess960=self.chess960, own=self.loadouts.get(color))
        # The host needs both sets to deal the board, but only after locking in.
        if color == 'w' and len(self.loadouts) == 2:
            result['loadouts'] = self.loadouts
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

    def _finish(self, winner):
        self.state['winner'] = winner
        if self.state.get('frames'):
            self.state['frames'][-1]['winner'] = winner
        self.revision += 1
        self.deadline = self.offer = None

    def _draw(self, color, decision):
        if decision == 'offer' and not self.offer:
            self.offer = color
        elif decision in ('accept', 'decline') and self.offer and color != self.offer:
            self.offer = None
            if decision == 'accept':
                self.state['agreed'] = True
                self._finish('draw')
        else:
            raise LanError('stale', 409)
        return {'offer': self.offer}

    def _commit(self, state, now):
        if (not isinstance(state, dict) or state.get('version') != 4 or state.get('bot')
                or state.get('turn') not in ('w', 'b') or 'winner' not in state
                or state['winner'] not in (None, 'w', 'b', 'draw')):
            raise LanError('invalid')
        if self.state is None:
            if (not self.guest or state.get('fortune', False) != self.fortune
                    or state.get('chess960') != self.chess960 or not self.fortune and
                    (len(self.loadouts) != 2 or state.get('loadouts') != self.loadouts)):
                raise LanError('setup', 409)
        elif self.state['winner'] or not self.pending:
            raise LanError('turn', 409)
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
        if data.get('protocol') != VERSION:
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
            return {'joined': True}
        secret = self.host if seat == 'host' else self.guest
        if not secret or not token_matches(data.get('token'), secret):
            raise LanError('seat', 403)
        now = monotonic()
        color = 'w' if seat == 'host' else 'b'
        # The room serializes expiry and move receipt. An intent received in
        # time stays valid while the host resolves dice rolls or reconnects.
        if self.deadline is not None and now >= self.deadline and not self.pending:
            self.pending = {'type': 'timeout'}
            self.bonk = {'id': self.revision, 'color': self.state['turn']}
        if action == 'sync':
            result = {'protocol': VERSION, 'revision': self.revision, 'joined': self.guest is not None}
            result.update(seconds=self.seconds, offer=self.offer, bonk=self.bonk,
                          remaining=max(0, self.deadline - now) if self.deadline is not None else None)
            if self.state is None:
                result['setup'] = self._setup(color)
            if data.get('revision') != self.revision:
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
                self.state['resigned'] = color
                self._finish('b' if color == 'w' else 'w')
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
            return self._commit(data.get('state'), now)
        raise LanError('missing', 404)


def lan_json(handler, limit):
    if handler.headers.get_content_type() != 'application/json':
        raise LanError('invalid', 415)
    try:
        size = int(handler.headers.get('Content-Length', 0))
        if not 0 < size <= limit:
            raise LanError('size', 413)
        data = json.loads(handler.rfile.read(size))
        if not isinstance(data, dict):
            raise LanError('invalid')
        return data
    except (ValueError, RecursionError) as exc:
        raise LanError('invalid') from exc


def reply(handler, data, status=200, mime='application/json'):
    if not isinstance(data, bytes):
        data = json.dumps(data, separators=(',', ':')).encode()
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


class GuestServer(ThreadingHTTPServer):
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
                if data.get('protocol') != VERSION:
                    raise LanError('protocol', 409)
                if self.server:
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
                return {'token': server.room.host, 'invites': invites}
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
