"""Exercise the actual Maia-3 graph on every supported host."""
import unittest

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
