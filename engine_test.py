"""Check engine discovery without requiring a Stockfish installation."""
import json
import threading
from http.client import HTTPConnection
import os
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import server


class OpeningTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        directory = patch.object(server, 'BOOK_DIR', Path(temp.name))
        directory.start()
        self.addCleanup(directory.stop)
        self.board = server.chess.Board()
        self.path = server.BOOK_DIR / server.BOOKS[1500][0]
        self.write_book([('e2e4', 3), ('d2d4', 1)])
        self.pos = dict(fen=self.board.fen(), moves=['e2e4', 'd2d4'], rating=1500, bookUntil=3)

    def write_book(self, entries):
        key = server.chess.polyglot.zobrist_hash(self.board)
        with self.path.open('wb') as file:
            for uci, weight in entries:
                move = server.chess.Move.from_uci(uci)
                raw = move.from_square << 6 | move.to_square
                file.write(struct.pack('>QHHI', key, raw, weight, 0))

    def test_weighted_book_and_allowed_moves(self):
        with patch('random.randint', side_effect=range(4)) as draw:
            results = [server.choose(self.pos) for _ in range(4)]
            draw.assert_called_with(0, 3)
            self.assertEqual([r['move'] for r in results], ['e2e4'] * 3 + ['d2d4'])
            self.assertTrue(all(r['source'] == 'book' for r in results))
        self.assertEqual(server.choose(dict(self.pos, moves=['d2d4']))['move'], 'd2d4')
        self.assertEqual(server.choose(dict(self.pos, moves=[])), {'fallback': True})

    def test_inclusive_last_black_reply(self):
        self.board.push_uci('e2e4')
        self.write_book([('e7e5', 1)])
        for last in (3, 4, 5, 6, 7):
            self.board.fullmove_number = last
            result = server.choose(dict(self.pos, fen=self.board.fen(), moves=['e7e5'], bookUntil=last))
            self.assertEqual(result, {'move': 'e7e5', 'source': 'book'})

    def test_maia_takes_over(self):
        self.board.fullmove_number = 4
        with patch.object(server, 'maia3_move') as maia, self.assertLogs(server.log, 'WARNING') as warnings:
            for changes in (dict(bookUntil=0),
                            dict(chess960=True), dict(fen=self.board.fen()), dict(moves=['g1f3']),
                            dict(rating=1200)):
                pos = dict(self.pos, **changes)
                move = pos['moves'][0]
                maia.return_value = server.chess.Move.from_uci(move)
                self.assertEqual(server.choose(pos), {'move': move})
            self.assertEqual(len(warnings.records), 1)  # Only the missing 1200 book.
            self.path.write_bytes(b'broken')
            self.assertEqual(server.choose(self.pos), {'move': 'e2e4'})
            self.assertEqual(len(warnings.records), 2)
            self.assertEqual(server.choose(self.pos), {'move': 'e2e4'})
            self.assertEqual(len(warnings.records), 2)

    def test_invalid_book_is_never_mapped(self):
        # Hold warning records throughout deletion, as test_maia_takes_over does.
        move = server.chess.Move.from_uci('e2e4')
        with patch.object(server, 'maia3_move', return_value=move), \
                patch.object(server.chess.polyglot, 'open_reader') as reader, \
                self.assertLogs(server.log, 'WARNING') as warnings:
            for data in (b'broken', b'', b'x' * 17):
                self.path.write_bytes(data)
                self.assertEqual(server.choose(self.pos), {'move': 'e2e4'})
                self.path.unlink()
            reader.assert_not_called()
            self.assertEqual(len(warnings.records), 1)


class ChoiceTests(unittest.TestCase):
    pos = dict(fen=server.chess.STARTING_FEN, moves=['e2e4'])

    @classmethod
    def setUpClass(cls):
        cls.http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()

    def post(self, data, expected, status=200):
        conn = HTTPConnection(*self.http.server_address, timeout=3)
        try:
            body = data if isinstance(data, bytes) else json.dumps(data)
            conn.request('POST', '/choose', body, {'Content-Type': 'application/json'})
            response = conn.getresponse()
            self.assertEqual(response.status, status)
            self.assertEqual(json.load(response), expected)
        finally:
            conn.close()

    def test_schema_and_legacy(self):
        invalid = [b'{', b' ' * 16384, None, [], {}, dict(moves=[]), dict(fen=self.pos['fen'])]
        for field, values in dict(fen=[None, 42, '8/8', 'x'*161, '9/8/8/8/8/8/8/8 w - - 0 1'],
                                  moves=[None, 'e2e4', {}, [[]], [12], ['a2a2'], ['0000'], ['a2a3k'],
                                         ['a2a3'] * 1025], rating=[True, '1500', 1500.0, 700, []],
                                  bookUntil=[True, 8, 3.0, None], chess960=[1, 'false', None]).items():
            invalid.extend(dict(self.pos, **{field: value}) for value in values)
        with patch.object(server, 'maia3_move', return_value=server.chess.Move.from_uci('e2e4')) as ai:
            for data in invalid:
                self.post(data, {'error': 'invalid_request'}, 400)
            ai.assert_not_called()
            self.post(self.pos, {'move': 'e2e4'})
            self.assertEqual(ai.call_args.args[2], 1500)
            self.post(dict(self.pos, moves=[]), {'fallback': True})
            self.post(dict(self.pos, fen='8/8/8/8/8/8/8/8 w - - 0 1', rating='lc0'),
                      {'fallback': True, 'reason': 'position'})

    def test_swift_and_position_boundaries(self):
        # A pinned Swift rook can take its attacker or expose its king.
        fen = '4r1k1/8/8/8/8/8/4R3/4K3 w - - 0 1'
        with patch.object(server, 'maia3_move', side_effect=lambda board, moves, rating: moves[0]) as ai:
            result = server.choose(dict(fen=fen, moves=['e2d2', 'e2e8'], bookUntil=0))
            self.assertEqual(result, {'move': 'e2e8'})
            self.assertEqual([m.uci() for m in ai.call_args.args[1]], ['e2e8'])
            self.assertEqual(server.choose(dict(fen=fen, moves=['e2d2'])), {'fallback': True})
            ai.assert_called_once()
        for fen in ('4k3/8/8/8/8/8/8/4R2K w - - 0 1',  # Opposing king exposed.
                    '4k2r/8/8/8/8/8/8/4R2K w - - 0 1',  # Both exposed.
                    'rnbqkbnr/pppppppp/8/8/P7/8/PPPPPPPP/RNBQKBNR w - - 0 1'):
            self.assertFalse(server.model_compatible(server.chess.Board(fen)))

    def test_concurrent_requests(self):
        from concurrent.futures import ThreadPoolExecutor
        entered, release = threading.Event(), threading.Event()
        slots = threading.BoundedSemaphore(2)

        def slow(*args):
            entered.set()
            release.wait(3)
            return server.chess.Move.from_uci('e2e4')

        with patch.object(server, 'ai_slots', slots), patch.object(server, 'maia3_move', side_effect=slow), \
                ThreadPoolExecutor(max_workers=2) as clients:
            first = clients.submit(self.post, self.pos, {'move': 'e2e4'})
            try:
                self.assertTrue(entered.wait(2))
                with slots:
                    self.post(self.pos, {'error': 'bot_busy'}, 429)
                second = clients.submit(self.post, self.pos, {'move': 'e2e4'})
            finally:
                release.set()
            first.result()
            second.result()

    def test_failure_categories(self):
        with self.assertLogs(server.log, 'WARNING'):
            for exc, code, label in [(FileNotFoundError('/private/path'), 503, 'bot_unavailable'),
                                     (server.chess.engine.EngineTerminatedError('exit'), 503, 'bot_unavailable'),
                                     (server.BotUnavailable('wrong version'), 503, 'bot_unavailable'),
                                     (server.InferenceError('NaN'), 503, 'inference_failed'),
                                     (TimeoutError(), 504, 'bot_timeout'),
                                     (RuntimeError('detail'), 500, 'internal_error')]:
                with patch.object(server.warlord, 'search', side_effect=exc):
                    self.post(dict(self.pos, rating='lc0'), {'error': label}, code)

    def test_deadline_admission_and_recovery(self):
        started, release = threading.Event(), threading.Event()

        def stall(*args):
            started.set()
            release.wait(5)
            return server.chess.Move.from_uci('e2e4')

        with patch.object(server, 'maia3_move', side_effect=stall) as ai, \
                patch.object(server, 'AI_RUN', .1), patch.object(server, 'AI_WAIT', .05), \
                self.assertLogs(server.log, 'WARNING'):
            try:
                self.post(self.pos, {'error': 'bot_timeout'}, 504)
                self.assertTrue(started.is_set())
                # The timed-out worker still owns one slot. Fill both waiting places.
                with server.ai_slots, server.ai_slots:
                    self.post(self.pos, {'error': 'bot_busy'}, 429)
                self.post(self.pos, {'error': 'bot_timeout'}, 504)
                self.assertEqual(ai.call_count, 1)
            finally:
                release.set()
            with server.ai_lock:
                pass
            self.post(self.pos, {'move': 'e2e4'})
            self.assertEqual(ai.call_count, 2)


class EngineTests(unittest.TestCase):
    def test_packaged_engine_is_private_to_the_app(self):
        with TemporaryDirectory(prefix='Fortune Chess ') as folder:
            exe = Path(folder) / server.ENGINE_NAME
            with patch.object(server, 'FROZEN', True), patch.object(server, 'BUNDLED_ENGINE', exe), \
                    patch.dict(os.environ, STOCKFISH_PATH='external-stockfish'), patch('shutil.which') as which:
                with self.assertRaises(FileNotFoundError):
                    server.stockfish_command()
                exe.touch()
                exe.chmod(0o755)
                self.assertEqual(server.stockfish_command(), str(exe))
                which.assert_not_called()

    def test_source_launcher(self):
        with TemporaryDirectory() as folder, patch.object(server, 'root', Path(folder)), \
                patch.dict(os.environ, STOCKFISH_PATH='custom'), patch('shutil.which', return_value='system'):
            staged = Path(folder) / 'build' / 'stockfish' / server.ENGINE_NAME
            self.assertEqual(server.stockfish_command(), 'custom')
            del os.environ['STOCKFISH_PATH']
            self.assertEqual(server.stockfish_command(), 'system')
            staged.parent.mkdir(parents=True)
            staged.touch()
            self.assertEqual(server.stockfish_command(), str(staged))

    def test_all_human_opponents_use_maia3(self):
        with patch.object(server, 'maia3_move', return_value=server.chess.Move.from_uci('d2d4')) as maia, \
                patch.object(server, 'stockfish_command') as stockfish:
            for rating in (600, 1000, 1200, 1500, 1800, 2000, 2400):
                pos = dict(fen=server.chess.STARTING_FEN, moves=['d2d4'], rating=rating)
                self.assertEqual(server.choose(pos), {'move': 'd2d4'})
                self.assertEqual(maia.call_args.args[2], rating)
            self.assertEqual(maia.call_count, 7)
            stockfish.assert_not_called()

    def test_warlord_search(self):
        with patch.object(server, 'stockfish_command', return_value='bundled'), \
                patch.object(server.chess.engine.SimpleEngine, 'popen_uci') as spawn:
            self.addCleanup(server.warlord.close)
            engine = spawn.return_value
            engine.returncode.done.return_value = False
            tokens = set()
            engine.id = {'name': 'Stockfish 19'}
            for level, count in (('warlord', 4), ('lc0', 2), ('warlord', 1)):
                moves = ['e2e4', 'd2d4', 'c2c4', 'g1f3'][:count]
                engine.analyse.return_value = [self.line('e2e4', 20)]
                pos = dict(fen=server.chess.STARTING_FEN, moves=moves, rating=level, bookUntil=7)
                self.assertEqual(server.choose(pos), {'move': 'e2e4'})
                self.assertEqual(spawn.call_args.args[0], ['bundled'])
                engine.configure.assert_called_with({'Threads': 1, 'Hash': 64})
                args, kwargs = engine.analyse.call_args
                tokens.add(kwargs['game'])
                self.assertEqual(args[1].time, 1.0)
                self.assertIsNone(args[1].nodes)
                self.assertEqual(kwargs['multipv'], min(3, count))
                self.assertCountEqual([m.uci() for m in kwargs['root_moves']], moves)
                if count == 4:
                    stale = server.warlord.timer
            self.assertEqual(len(tokens), 3)
            spawn.assert_called_once()
            server.warlord.close(stale)
            engine.close.assert_not_called()
            server.warlord.close(server.warlord.timer)
            engine.close.assert_called_once()
            engine.analyse.side_effect = server.chess.engine.EngineTerminatedError('exit')
            with self.assertRaises(server.chess.engine.EngineTerminatedError):
                server.choose(pos)
            self.assertIsNone(server.warlord.engine)
            engine.analyse.side_effect = None
            self.assertEqual(server.choose(pos), {'move': 'e2e4'})
            self.assertEqual(spawn.call_count, 3)
            engine.returncode.done.return_value = True
            engine.id = {'name': 'Stockfish 17.1'}
            with self.assertRaisesRegex(RuntimeError, 'Stockfish 19'):
                server.choose(pos)

    @staticmethod
    def line(uci, cp):
        score = server.chess.engine.Cp(cp) if isinstance(cp, int) else cp
        return {'score': server.chess.engine.PovScore(score, server.chess.WHITE),
                'pv': [server.chess.Move.from_uci(uci)]}

    def test_top_three_inclusive_window_and_perspective(self):
        for white in (True, False):
            board = server.chess.Board()
            board.turn = white
            uci = ['e2e4', 'd2d4', 'c2c4', 'g1f3'] if white else ['e7e5', 'd7d5', 'c7c5', 'g8f6']
            moves = [server.chess.Move.from_uci(m) for m in uci]
            lines = [self.line(m, cp if white else -cp)
                     for m, cp in zip(uci, [-20, -50, -51, -20])]
            with patch.object(server.random, 'choice', side_effect=lambda pool: pool[-1]) as pick:
                self.assertEqual(server.warlord_move(board, moves, lines), moves[1])
                pick.assert_called_with(moves[:2])
                lines[2] = self.line(uci[2], -50 if white else 50)
                self.assertEqual(server.warlord_move(board, moves, lines), moves[2])
                pick.assert_called_with(moves[:3])

    def test_mate_distance_and_incomplete_lines(self):
        board = server.chess.Board()
        moves = list(board.legal_moves)
        mate = server.chess.engine.Mate
        for scores in [(mate(1), mate(3), 2000), (mate(-5), mate(-2), mate(-1)), (-500, mate(-5), mate(-1))]:
            lines = [self.line(m.uci(), score) for m, score in zip(moves, scores)]
            with patch.object(server.random, 'choice', wraps=server.random.choice) as pick:
                self.assertEqual(server.warlord_move(board, moves, lines), moves[0])
                pick.assert_called_once_with([moves[0]])
        lines = [{}, self.line(moves[0].uci(), 90), self.line(moves[1].uci(), 10)]
        self.assertEqual(server.warlord_move(board, moves[1:], lines), moves[1])
        with self.assertRaises(RuntimeError):
            server.warlord_move(board, moves, [{'pv': []}])

    def test_unrepresentable_conversions_use_game_fallback(self):
        with patch.object(server, 'stockfish_command') as launch:
            for fen in ('rnbqkbnr/ppp1pppp/8/3P4/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 2',
                        '4k3/8/8/8/8/2Q5/PPPPPPPP/3QK3 w - - 0 1'):
                board = server.chess.Board(fen)
                self.assertTrue(server.model_compatible(board))
                result = server.choose(dict(fen=fen, moves=[m.uci() for m in board.legal_moves],
                                            rating=server.WARLORD))
                self.assertTrue(result['fallback'])
            launch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
