"""Exercise the actual Maia-3 graph on every supported host."""
import unittest
from unittest.mock import patch

import numpy as np

import bot_models as models
import server as s


class ModelTest(unittest.TestCase):
    def test_policy_coordinates(self):
        for white, move in ((True, 'e2e4'), (False, 'e7e5')):
            self.assertEqual(models.policy_index(s.chess.Move.from_uci(move), white), 12 * 64 + 28)
        for i, piece in enumerate('qrbn'):
            for uci in ('b7a8', 'b2a1'):
                m = s.chess.Move.from_uci(uci + piece)
                self.assertEqual(models.policy_index(m, uci == 'b7a8'), 4096 + 32 + i)

    def test_temperature(self):
        board = s.chess.Board()
        moves = [s.chess.Move.from_uci(m) for m in ('e2e4', 'd2d4')]
        # Higher scores outside the eligible set must never enter the draw.
        logits = np.full((1, 4352), 2000.0)
        for move, score in zip(moves, (1000, 999)):
            logits[0, models.policy_index(move, True)] = score
        with patch.object(models, 'session') as session, patch.object(models.random, 'choices') as draw:
            session.return_value.run.return_value = (logits,)
            draw.return_value = [moves[1]]
            self.assertEqual(models.maia3_move(board, moves, 600), moves[1])
            self.assertEqual(draw.call_args.args[0], moves)
            np.testing.assert_allclose(draw.call_args.kwargs['weights'], [1, np.exp(-1)])
            models.maia3_move(board, moves, 600, temperature=2)
            np.testing.assert_allclose(draw.call_args.kwargs['weights'], [1, np.exp(-0.5)])
            self.assertEqual(models.maia3_move(board, moves, 600, temperature=0), moves[0])
            for invalid in (-1, float('nan'), float('inf')):
                with self.assertRaises(ValueError):
                    models.maia3_move(board, moves, 600, temperature=invalid)

    def test_invalid_policy(self):
        board = s.chess.Board()
        moves = list(board.legal_moves)[:2]
        with patch.object(models, 'session') as session:
            with self.assertRaises(ValueError):
                models.maia3_move(board, [], 600)
            session.assert_not_called()
            logits = np.full((1, 4352), np.nan)
            session.return_value.run.return_value = (logits,)
            a, b = [models.policy_index(m, True) for m in moves]
            logits[0, a] = 1e30
            for bad in (np.inf, -np.inf, np.nan):
                logits[0, b] = bad
                for temperature in (0, 1):
                    with self.assertRaisesRegex(models.InferenceError, 'Non-finite'):
                        models.maia3_move(board, moves, 600, temperature)
            logits[0, b] = -1e30
            self.assertEqual(models.maia3_move(board, moves, 600), moves[0])

    def test_rated_network(self):
        for level in models.MAIA3:
            board = s.chess.Board()
            for _ in range(2):
                legal = [m.uci() for m in board.legal_moves]
                pick = s.choose(dict(fen=board.fen(), moves=legal, rating=level))['move']
                self.assertIn(pick, legal)
                board.push_uci(pick)
            print(level, board.move_stack)
            self.assertEqual(s.choose(dict(fen=s.chess.STARTING_FEN, moves=['a2a3'], rating=level)),
                             {'move': 'a2a3'})
            board = s.chess.Board('4k3/8/8/8/8/8/8/6KR w H - 0 1', chess960=True)
            self.assertEqual(s.choose(dict(fen=board.shredder_fen(), chess960=True, moves=['g1h1'],
                                           rating=level, bookUntil=7)), {'move': 'g1h1'})


if __name__ == '__main__':
    unittest.main()
