"""Check engine discovery without requiring an Lc0 installation."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import server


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
