"""LAN transport integration on the loopback interface with real HTTP requests."""
import json
import subprocess
import tempfile
import threading
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import lan
import server


class LanTests(unittest.TestCase):
    def setUp(self):
        self.service = lan.LanService(server.root / 'fortune-chess.html')
        self.addCleanup(self.service.close)
        httpd = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        self.addCleanup(thread.join, timeout=0)
        for replacement in (patch.object(server.Handler, 'lan', self.service),
                            patch.object(lan, 'host_addresses', return_value=['127.0.0.1'])):
            replacement.start()
            self.addCleanup(replacement.stop)
        self.local = f'http://127.0.0.1:{httpd.server_port}'
        with patch('socket.getfqdn', side_effect=AssertionError('Guest listener must bind without DNS')):
            started = self.post(self.local, '/lan/host/start')
        self.host_key = started['token']
        self.remote, self.invite = started['invites'][0].split('/#invite=')
        self.guest_key = 'b' * 64

    def post(self, url, path, *, status=200, origin=None, **body):
        request = Request(url + path, data=json.dumps(dict(protocol=1, **body)).encode(),
                          headers={'Origin': origin or url, 'Content-Type': 'application/json'})
        try:
            with urlopen(request, timeout=5) as response:
                self.assertEqual(response.status, status)
                return json.load(response)
        except HTTPError as error:
            self.assertEqual(error.code, status)
            if error.headers.get_content_type() == 'application/json':
                return json.load(error)

    def host(self, action, **body):
        return self.post(self.local, '/lan/host/' + action, token=self.host_key, **body)

    def guest(self, action, **body):
        return self.post(self.remote, '/lan/' + action, token=self.guest_key, **body)

    def join(self):
        return self.post(self.remote, '/lan/join', token=self.invite, key=self.guest_key)

    def setup_game(self):
        self.join()
        w = dict.fromkeys('kqrbnp', 'swift')
        b = dict.fromkeys('kqrbnp', 'brave')
        self.guest('skills', revision=0, skills={'k': 'swift'}, status=400)
        self.guest('skills', revision=0, skills=dict(b, k='cheat'), status=400)
        self.guest('skills', revision=0, skills=b)
        self.guest('skills', revision=0, skills=b)
        self.guest('skills', revision=0, skills=w, status=409)
        self.assertNotIn('loadouts', self.host('sync')['setup'])
        self.host('skills', revision=0, skills=w)
        self.assertEqual(self.guest('sync')['setup']['own'], b)
        self.assertNotIn('loadouts', self.guest('sync')['setup'])
        both = self.host('sync')['setup']['loadouts']
        self.assertEqual(both, {'w': w, 'b': b})
        state = dict(version=4, turn='w', winner=None, frames=[{'winner': None}], loadouts=both)
        self.host('commit', revision=0, state=dict(state, loadouts=dict(w=w, b=w)), status=409)
        self.assertEqual(self.host('commit', revision=0, state=state), {'revision': 1})
        return state

    def test_draw(self):
        state = self.setup_game()
        self.host('draw', decision='offer', revision=1)
        self.assertEqual(self.guest('sync')['offer'], 'w')
        self.host('draw', decision='accept', revision=1, status=409)
        self.guest('draw', decision='decline', revision=1)
        self.assertIsNone(self.host('sync')['offer'])
        self.guest('draw', decision='offer', revision=1)
        self.host('draw', decision='accept', revision=1)
        self.host('commit', revision=1, state=state, status=409)
        for seat in (self.host, self.guest):
            result = seat('sync', revision=1)
            self.assertEqual(result['revision'], 2)
            self.assertEqual(result['state']['winner'], 'draw')
            self.assertTrue(result['state']['agreed'])
            self.assertEqual(result['state']['frames'][-1]['winner'], 'draw')
            self.assertIsNone(result['remaining'])

    def test_host_resignation(self):
        self.service.server.room.seconds = 60
        self.host('resign', revision=0, status=409)
        state = self.setup_game()
        self.guest('draw', decision='offer', revision=1)
        self.host('resign', revision=0, status=409)
        self.host('resign', revision=1, color='b')
        self.host('commit', revision=1, state=state, status=409)
        self.guest('resign', revision=2, status=409)
        for seat in (self.host, self.guest):
            result = seat('sync', revision=-1)
            self.assertEqual(result['state']['winner'], 'b')
            self.assertEqual(result['state']['resigned'], 'w')
            self.assertEqual(result['state']['frames'][-1]['winner'], 'b')
            self.assertIsNone(result['offer'])
            self.assertIsNone(result['remaining'])

    def test_two_clients(self):
        self.run_clients(False)

    def test_guest_resignation(self):
        self.run_clients(True)

    def run_clients(self, resign):
        room = self.service.server.room
        room.seconds = 60

        def clock():
            return 70 if room.state and room.state['ply'] >= 2 else 10

        info = dict(local=self.local, remote=self.remote, host=self.host_key, invite=self.invite, resign=resign)
        with patch.object(lan, 'monotonic', side_effect=clock):
            subprocess.run(['node', str(server.root / 'lan_flow.cjs')], check=True,
                           input=json.dumps(info), text=True, timeout=45)

    def test_clock(self):
        for invalid in (True, -1, 14, 601, '60'):
            with self.assertRaises(lan.LanError):
                lan.Room(seconds=invalid)
        self.service.server.room.seconds = 60
        move = dict(type='move', **{'from': 52, 'to': 36, 'promotion': 'q'})
        with patch.object(lan, 'monotonic', return_value=10) as now:
            self.assertIsNone(self.host('sync')['remaining'])
            state = self.setup_game()
            self.assertEqual(self.guest('sync')['remaining'], 60)
            now.return_value = 55
            self.assertEqual(self.host('sync')['remaining'], 15)
            self.host('draw', decision='offer', revision=1)
            self.guest('draw', decision='decline', revision=1)
            self.host('action', revision=1, command=move)
            self.host('commit', revision=1, state=state)  # rejected by rules
            self.assertEqual(self.host('sync')['remaining'], 15)
            now.return_value = 70
            self.host('action', revision=2, command=move, status=409)
            self.assertEqual(self.host('sync')['pending'], {'type': 'timeout'})
            self.assertEqual(self.guest('sync')['bonk'], {'id': 2, 'color': 'w'})
            state.update(turn='b', ply=1)
            self.host('commit', revision=2, state=state)
            self.assertEqual(self.guest('sync')['remaining'], 60)
            now.return_value = 129
            self.guest('action', revision=3, command=move)
            now.return_value = 134
            self.assertEqual(self.host('sync')['pending'], move)
            self.host('commit', revision=3, state=dict(state, turn='w', ply=2))
            self.assertEqual(self.host('sync')['remaining'], 60)

    def test_room_join_commands_and_reconnect(self):
        with urlopen(self.remote, timeout=5) as response:
            html = response.read()
            self.assertIn(b'const LAN_GUEST=true;', html)
            self.assertIn(b'const INITIAL_EDITS=null;', html)
        self.assertEqual(self.join(), {'joined': True})
        self.assertEqual(self.join(), {'joined': True})
        self.assertEqual(self.post(self.remote, '/lan/join', token=self.invite,
                                   key='c' * 64, status=409)['error'], 'full')
        self.assertEqual(self.guest('sync', revision=-1)['revision'], 0)
        self.setup_game()
        self.assertIsNone(self.guest('sync')['remaining'])
        move = {'type': 'move', 'from': 12, 'to': 28, 'promotion': 'q'}
        self.assertEqual(self.guest('action', revision=1, command=move, status=409)['error'], 'turn')
        self.host('action', revision=1, command=move)
        self.host('commit', revision=1, state=dict(version=4, turn='b', winner=None))
        self.assertEqual(self.guest('action', revision=1, command=move, status=409)['error'], 'stale')
        self.assertEqual(self.guest('action', revision=2, command=dict(move, **{'from': -1}),
                                    status=400)['error'], 'invalid')
        self.assertEqual(self.guest('action', revision=2, command=move), {'queued': True})
        self.assertEqual(self.guest('action', revision=2, command=move), {'queued': True})
        self.assertEqual(self.host('sync', revision=2)['pending'], move)
        self.assertEqual(self.guest('sync', revision=2)['pending'], True)
        self.assertNotIn('state', self.guest('sync', revision=2))
        self.host('commit', revision=2, state=dict(version=4, turn='w', winner=None))
        self.assertEqual(self.guest('sync', revision=2)['state']['turn'], 'w')
        self.assertIsNone(self.host('sync', revision=3)['pending'])
        self.assertEqual(self.host('close'), {'closed': True})

    def test_sound_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, 'root', Path(tmp)):
            page = Path(tmp) / 'fortune-chess.html'
            page.write_bytes(b'const SOUND_FILES=null;')
            folder = Path(tmp) / 'sounds'
            with patch.object(self.service.server, 'html_path', page):
                for url in (self.local, self.remote):
                    with urlopen(url, timeout=5) as response:
                        self.assertIn(b'const SOUND_FILES=[];', response.read())
                folder.mkdir()
                (folder / 'move.wav').write_bytes(b'RIFFdata')
                (folder / 'private.wav').write_bytes(b'private')
                for url in (self.local, self.remote):
                    with urlopen(url, timeout=5) as response:
                        self.assertIn(b'const SOUND_FILES=["move.wav"];', response.read())
                    request = Request(url + '/sounds/move.wav', headers={'Range': 'bytes=0-1'})
                    with urlopen(request, timeout=5) as response:
                        self.assertEqual(response.status, 206)
                        self.assertEqual(response.headers['Content-Range'], 'bytes 0-1/8')
                        self.assertEqual(response.headers.get_content_type(), 'audio/wav')
                        self.assertEqual(response.read(), b'RI')
                    with urlopen(url + '/sounds/move.wav', timeout=5) as response:
                        self.assertEqual(response.read(), b'RIFFdata')
                    for name in ('capture.mp3', 'private.wav', '../fortune-chess.html'):
                        with self.assertRaises(HTTPError) as error:
                            urlopen(url + '/sounds/' + name, timeout=5)
                        self.assertEqual(error.exception.code, 404)

    def test_private_endpoints_and_origin(self):
        for path in ('/games', '/progress', '/dialogue', '/choose', '/lan/host/commit'):
            with self.assertRaises(HTTPError) as error:
                urlopen(self.remote + path, timeout=5)
            self.assertEqual(error.exception.code, 404)
            self.post(self.remote, path, status=404)
        self.post(self.remote, '/lan/join', token=self.invite, key=self.guest_key,
                  origin='http://other.invalid', status=403)
        self.post(self.remote, '/lan/join', token='incorrect', key=self.guest_key, status=403)
        self.guest('sync', status=403)
        self.post(self.local, '/lan/host/start', origin=self.remote, status=403)
        self.post(self.local, '/lan/host/close', token=self.invite, status=403)
        self.post(self.remote, '/lan/sync', token=self.host_key, status=403)


if __name__ == '__main__':
    unittest.main()
