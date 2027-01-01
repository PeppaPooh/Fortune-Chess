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
from graphics import MIME, routes
import server
from lan import host_addresses as discover


class LanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Produce real v5 records, including a clock expiry without a command.
        script = """
        const {runGame}=require('./game-test.cjs');
        runGame(`
        draft={w:Object.fromEntries(Object.keys(TYPES).map(k=>[k,'swift'])),
               b:Object.fromEntries(Object.keys(TYPES).map(k=>[k,'brave']))};
        startMatch();game.rng=()=>.99;
        const states=[structuredClone(lanRecord())];
        for(const command of [{type:'timeout'}, {type:'move',from:12,to:28,promotion:'q'}]){
         assert(applyLanCommand(command));states.push(structuredClone(lanRecord()));
        }
        console.log(JSON.stringify(states));
        `);
        """
        cls.states = json.loads(subprocess.check_output(['node', '-e', script], cwd=server.root))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for key, path in [('SAVES', 'saved_games'), ('PROGRESS', 'fortune-mode-wins.json')]:
            replacement = patch.object(server, key, Path(tmp.name) / path)
            replacement.start()
            self.addCleanup(replacement.stop)
        self.service = lan.LanService(server.GAME)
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
            started = self.post(self.local, '/lan/host/start', key='a' * 64)
        self.host_key = started['token']
        self.remote, self.invite = started['invites'][0].split('/#invite=')
        self.guest_key = 'b' * 64

    def post(self, url, path, *, status=200, origin=None, **body):
        request = Request(url + path, data=json.dumps({'protocol': lan.VERSION, **body}).encode(),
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
        state = self.states[0]
        self.host('commit', revision=0, state=dict(state, loadouts=dict(w=w, b=w)), status=409)
        self.assertEqual(self.host('commit', revision=0, state=state), {'revision': 1})
        return state

    def test_start_retry_and_presence(self):
        again = self.post(self.local, '/lan/host/start', key='a' * 64)
        self.assertEqual(again['token'], self.host_key)
        self.assertEqual(self.post(self.local, '/lan/host/start', key='c' * 64, status=409)['error'], 'active')
        self.post(self.local, '/lan/host/start', key='bad', status=400)
        with patch.object(lan, 'monotonic', return_value=10) as now:
            self.join()
            self.assertTrue(self.host('sync', client='tab-1')['peerOnline'])
            self.assertFalse(self.host('sync', client='tab-2')['duplicate'])
            self.assertTrue(self.host('sync', client='tab-1')['duplicate'])
            now.return_value = 18
            result = self.host('sync', client='tab-2')
            self.assertFalse(result['duplicate'])
            self.assertFalse(result['peerOnline'])
            self.assertTrue(result['joined'])
            self.post(self.remote, '/lan/join', token=self.invite, key='d' * 64, status=409)
            self.join()
            self.assertTrue(self.host('sync')['peerOnline'])

    def test_publication_and_resume(self):
        self.setup_game()
        room = self.service.server.room
        barrier = threading.Barrier(2, timeout=5)
        snapshots = []

        def sync():
            response = room.request('guest', 'sync', dict(protocol=lan.VERSION, token=self.guest_key))
            barrier.wait()
            barrier.wait()
            snapshots.append(json.loads(json.dumps(response)))

        reader = threading.Thread(target=sync)
        reader.start()
        barrier.wait()
        self.guest('resign', revision=1)
        barrier.wait()
        reader.join(5)
        self.assertEqual(snapshots[0]['revision'], 1)
        self.assertEqual(snapshots[0]['state'], self.states[0])
        terminal = self.host('sync', revision=1, append=True)['state']
        self.assertEqual(terminal['frames'][-1]['winner'], 'w')
        self.assertEqual(terminal['resigned'], 'b')

    def test_invalid_and_incremental_commits(self):
        self.setup_game()
        room = self.service.server.room
        room.deadline = 0
        self.assertTrue(self.guest('sync')['pending'])
        good = self.states[1]
        self.assertEqual(self.host('sync', protocol=1, status=409)['error'], 'protocol')
        for changes in [dict(version=3), dict(board=[]), dict(commands=[{}]), dict(frames=[]), dict(turn='w'),
                        dict(events=[]), dict(storySeed=-1), dict(editions={'0': {}}),
                        dict(frames=[good['frames'][0], dict(good['frames'][1], fx=[{}])])]:
            self.host('commit', revision=1, state=dict(good, **changes), status=400)
        for changes in [dict(fortune=True), dict(loadouts={}), dict(chess960=0)]:
            self.host('commit', revision=1, state=dict(good, **changes), status=409)
        self.assertEqual(room.revision, 1)
        self.assertEqual(room.pending, {'type': 'timeout'})
        with patch.object(lan, 'SNAPSHOT_LIMIT', room.history_bytes):
            self.assertEqual(self.host('commit', revision=1, state=good, status=413)['error'], 'size')
        self.assertEqual(room.revision, 1)
        for revision, state in enumerate(self.states[1:], 1):
            if revision == 2:
                move = dict(type='move', **{'from': 12, 'to': 28, 'promotion': 'q'})
                self.guest('action', revision=revision, command=move)
            tail = dict(state)
            for k in lan.HISTORY:
                tail[k] = state[k][len(self.states[revision-1][k]):]
            self.host('commit', revision=revision, state=tail, append=True)
            self.assertEqual(self.guest('sync', revision=revision, append=True)['delta'], tail)
            self.assertEqual(self.guest('sync', revision=-1, append=True)['state'], state)
        self.assertEqual(self.guest('sync', revision=1, append=True)['state'], self.states[2])
        self.assertNotIn('delta', self.guest('sync', revision=3, append=True))
        self.assertEqual(self.host('commit', revision=2, state=tail, append=True, status=409)['error'], 'stale')

    def test_swift_timeout_while_host_away(self):
        script = """
        require('./game-test.cjs').runGame(`
        draft={w:Object.fromEntries(Object.keys(TYPES).map(k=>[k,'brutal'])),
               b:Object.fromEntries(Object.keys(TYPES).map(k=>[k,'swift']))};
        startMatch();
        const records=[structuredClone(lanRecord())];
        for(const [a,b] of [[52,36],[11,27],[36,27]]){
         game.rng=()=>.99;
         const roll=Engine.prototype.roll;
         game.roll=function(label,...args){
          this.rng=()=>label==='swift'?0:.99;
          return roll.call(this,label,...args);
         };
         assert(game.command(a,b));records.push(structuredClone(lanRecord()));
        }
        assert(game.pending);
        assert(applyLanCommand({type:'timeout'}));
        assert(!game.pending&&game.board[27].color==='w');
        records.push(structuredClone(lanRecord()));
        decode(structuredClone(records.at(-1)));
        console.log(JSON.stringify(records));
        `);
        """
        records = json.loads(subprocess.check_output(['node', '-e', script], cwd=server.root))
        self.join()
        for call, color in [(self.host, 'w'), (self.guest, 'b')]:
            call('skills', revision=0, skills=records[0]['loadouts'][color])
        self.service.server.room.seconds = 15
        with patch.object(lan, 'monotonic', return_value=100) as now:
            self.host('commit', revision=0, state=records[0])
            for rev, call in enumerate((self.host, self.guest, self.host), 1):
                command = records[rev]['commands'][-1]
                call('action', revision=rev, command={'type': 'move', 'from': command['a'],
                                                     'to': command['b'], 'promotion': 'q'})
                self.host('commit', revision=rev, state=records[rev])
            now.return_value = 115
            for _ in range(3):
                sync = self.guest('sync', revision=4)
                self.assertTrue(sync['pending'])
                self.assertFalse(sync['peerOnline'])
                self.assertEqual(sync['bonk'], {'id': 4, 'color': 'b'})
            self.assertEqual(self.host('sync')['pending'], {'type': 'timeout'})
            self.host('commit', revision=4, state=records[4])
            self.host('commit', revision=4, state=records[4], status=409)
            resumed = self.guest('sync')
            self.assertEqual(resumed['state']['events'].count({'type':'timeout','color':'b'}), 1)
            self.assertEqual(resumed['remaining'], 15)
            self.assertFalse(resumed['pending'])

    def test_limits_and_discovery(self):
        import socket
        from io import BytesIO
        from types import SimpleNamespace
        from email.message import Message
        headers = Message()
        headers['Content-Type'] = 'application/json'
        headers['Content-Length'] = '3'
        fake = SimpleNamespace(headers=headers, rfile=BytesIO(b'{}'))
        with self.assertRaisesRegex(lan.LanError, 'invalid'):
            lan.lan_json(fake, 3)
        with self.assertRaisesRegex(lan.LanError, 'size'):
            lan.lan_json(fake, 2)
        server_obj = self.service.server
        with patch.object(server_obj, 'slots', threading.BoundedSemaphore(0)), \
                patch.object(server_obj, 'shutdown_request') as stop:
            server_obj.process_request('test socket', ('127.0.0.1', 0))
            stop.assert_called_once_with('test socket')
        with patch.object(socket, 'socket') as sock, patch.object(socket, 'getaddrinfo') as dns:
            sock.return_value.__enter__.return_value.getsockname.return_value = ('10.0.0.1', 0)
            dns.return_value = [(None, None, None, None, (ip, 0)) for ip in
                                ['192.168.1.2', '127.0.0.1', '8.8.8.8', '10.0.0.1']]
            self.assertEqual(discover(), ['10.0.0.1', '192.168.1.2'])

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
            state = self.states[1]
            self.host('commit', revision=2, state=state)
            self.assertEqual(self.guest('sync')['remaining'], 60)
            now.return_value = 129
            move = dict(move, **{'from': 12, 'to': 28})
            self.guest('action', revision=3, command=move)
            now.return_value = 134
            self.assertEqual(self.host('sync')['pending'], move)
            self.host('commit', revision=3, state=self.states[2])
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
        with patch.object(lan, 'monotonic', return_value=50):
            self.service.server.room.deadline = 49
            self.assertEqual(self.host('sync')['pending'], {'type': 'timeout'})
            self.host('commit', revision=1, state=self.states[1])
        self.assertEqual(self.guest('action', revision=1, command=move, status=409)['error'], 'stale')
        self.assertEqual(self.guest('action', revision=2, command=dict(move, **{'from': -1}),
                                    status=400)['error'], 'invalid')
        self.assertEqual(self.guest('action', revision=2, command=move), {'queued': True})
        self.assertEqual(self.guest('action', revision=2, command=move), {'queued': True})
        self.assertEqual(self.host('sync', revision=2)['pending'], move)
        self.assertEqual(self.guest('sync', revision=2)['pending'], True)
        self.assertNotIn('state', self.guest('sync', revision=2))
        self.host('commit', revision=2, state=self.states[2])
        self.assertEqual(self.guest('sync', revision=2)['state']['turn'], 'w')
        self.assertIsNone(self.host('sync', revision=3)['pending'])
        self.assertEqual(self.host('close'), {'closed': True})

    def test_graphics(self):
        for url in (self.local, self.remote):
            with urlopen(url, timeout=5) as response:
                page = response.read()
                self.assertNotIn(b'data:image/', page)
            for route, path in routes().items():
                self.assertIn(route[1:].encode(), page)
                with urlopen(url + route, timeout=5) as response:
                    self.assertEqual(response.headers.get_content_type(), MIME[path.suffix])
                    self.assertEqual(response.read(), path.read_bytes())
            for name in ('../game.html', '%2e%2e/server.py', 'icons/Favicon.png',
                         'icons/ui/dice.webp', 'artwork/cover.webp/..'):
                with self.assertRaises(HTTPError) as error:
                    urlopen(url + '/assets/' + name, timeout=5)
                self.assertEqual(error.exception.code, 404)

    def test_sound_files(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(server, 'root', Path(tmp)):
            page = Path(tmp) / server.GAME.name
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
                    with patch.object(Path, 'read_bytes', side_effect=AssertionError('whole-file read')), \
                            urlopen(request, timeout=5) as response:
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
        for path in ('/games', '/progress', '/career', '/dialogue', '/choose', '/lan/host/commit'):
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
