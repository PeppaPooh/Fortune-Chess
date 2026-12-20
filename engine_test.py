"""Check engine discovery without requiring a Stockfish installation."""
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
        with patch.object(server, 'maia3_move') as maia:
            for changes in (dict(bookUntil=0), dict(bookUntil=8), dict(bookUntil=3.0),
                            dict(chess960=True), dict(fen=self.board.fen()), dict(moves=['g1f3']),
                            dict(rating=1200)):
                pos = dict(self.pos, **changes)
                move = pos['moves'][0]
                maia.return_value = server.chess.Move.from_uci(move)
                self.assertEqual(server.choose(pos), {'move': move})
            self.path.write_bytes(b'broken')
            self.assertEqual(server.choose(self.pos), {'move': 'e2e4'})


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
            engine = spawn.return_value.__enter__.return_value
            engine.id = {'name': 'Stockfish 19'}
            for level, count in (('warlord', 4), ('lc0', 2), ('warlord', 1)):
                moves = ['e2e4', 'd2d4', 'c2c4', 'g1f3'][:count]
                engine.analyse.return_value = [self.line('e2e4', 20)]
                pos = dict(fen=server.chess.STARTING_FEN, moves=moves, rating=level, bookUntil=7)
                self.assertEqual(server.choose(pos), {'move': 'e2e4'})
                self.assertEqual(spawn.call_args.args[0], ['bundled'])
                engine.configure.assert_called_with({'Threads': 1, 'Hash': 64})
                args, kwargs = engine.analyse.call_args
                self.assertEqual(args[1].time, 1.0)
                self.assertIsNone(args[1].nodes)
                self.assertEqual(kwargs['multipv'], min(3, count))
                self.assertCountEqual([m.uci() for m in kwargs['root_moves']], moves)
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
