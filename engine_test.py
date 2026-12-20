"""Check engine discovery without requiring an Lc0 installation."""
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
        with patch.object(server.chess.engine.SimpleEngine, 'popen_uci') as spawn:
            engine = spawn.return_value.__enter__.return_value
            for changes in (dict(bookUntil=0), dict(bookUntil=8), dict(bookUntil=3.0),
                            dict(chess960=True), dict(fen=self.board.fen()), dict(moves=['g1f3']),
                            dict(rating=1200)):
                pos = dict(self.pos, **changes)
                move = pos['moves'][0]
                engine.play.return_value.move = server.chess.Move.from_uci(move)
                self.assertEqual(server.choose(pos), {'move': move})
            self.path.write_bytes(b'broken')
            self.assertEqual(server.choose(self.pos), {'move': 'e2e4'})


class EngineTests(unittest.TestCase):
    def test_packaged_engine_is_private_to_the_app(self):
        with TemporaryDirectory(prefix='Fortune Chess ') as folder:
            exe = Path(folder) / server.ENGINE_NAME
            with patch.object(server, 'FROZEN', True), patch.object(server, 'BUNDLED_ENGINE', exe), \
                    patch.dict(os.environ, LC0_PATH='external-lc0'), patch('shutil.which') as which:
                with self.assertRaises(FileNotFoundError):
                    server.lc0_command()
                exe.touch()
                exe.chmod(0o755)
                self.assertEqual(server.lc0_command(), str(exe))
                which.assert_not_called()

    def test_source_launcher(self):
        with TemporaryDirectory() as folder, patch.object(server, 'root', Path(folder)), \
                patch.dict(os.environ, LC0_PATH='custom'), patch('shutil.which', return_value='system'):
            staged = Path(folder) / 'build' / 'lc0' / server.ENGINE_NAME
            self.assertEqual(server.lc0_command(), 'custom')
            del os.environ['LC0_PATH']
            self.assertEqual(server.lc0_command(), 'system')
            staged.parent.mkdir(parents=True)
            staged.touch()
            self.assertEqual(server.lc0_command(), str(staged))

    def test_model_paths_and_backend(self):
        with patch.object(server, 'FROZEN', True), patch.object(server, 'lc0_command', return_value='bundled'), \
                patch.object(server.chess.engine.SimpleEngine, 'popen_uci') as spawn:
            engine = spawn.return_value.__enter__.return_value
            engine.options['Backend'].default = 'eigen'
            engine.play.return_value.move = server.chess.Move.from_uci('e2e4')
            for rating in (1200, 1500, 1800):
                pos = dict(fen=server.chess.STARTING_FEN, moves=['e2e4'], rating=rating)
                self.assertEqual(server.choose(pos), {'move': 'e2e4'})
                command = spawn.call_args.args[0]
                self.assertEqual(command[0], 'bundled')
                self.assertIn('--backend=eigen', command)
                self.assertIn(f'--weights=maia-{rating}.pb.gz', command)
                self.assertEqual(spawn.call_args.kwargs['cwd'], str(server.root))
            engine.options['Backend'].default = 'other'
            with self.assertRaises(RuntimeError):
                server.choose(pos)


if __name__ == '__main__':
    unittest.main()
