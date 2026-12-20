"""Pinned Maia-3 policy. Only the staging command accesses the network."""
from functools import lru_cache
from pathlib import Path
import sys

from opening_books import download

MODEL_DIR = Path(__file__).resolve().parent / ('models' if getattr(sys, 'frozen', False) else 'build/models')
MAIA3 = (600, 1000, 1200, 1500, 1800, 2000, 2400)
WARLORD = 'warlord'
HUMAN = 'maia3-5m.fp32.onnx'
ASSETS = {
    HUMAN: ('https://huggingface.co/bqrio/maia3-onnx/resolve/main/' + HUMAN,
            '02944645ab2454f628aa814887e5d4bdcd1b4f58b1aed6cfdbd1bbfbc55b7e4a'),
}


@lru_cache(maxsize=1)
def session():
    import onnxruntime as ort
    config = ort.SessionOptions()
    config.intra_op_num_threads = 1
    config.inter_op_num_threads = 1
    return ort.InferenceSession(str(MODEL_DIR / HUMAN), config, providers=['CPUExecutionProvider'])


def policy_index(move, white):
    # Rank reflection puts the mover at the bottom. Promotions have a separate
    # source-file, destination-file, piece block after the 64 x 64 normal moves.
    if move.promotion:
        return 4096 + ((move.from_square % 8) * 8 + move.to_square % 8) * 4 + (5 - move.promotion)
    flip = 0 if white else 56
    return (move.from_square ^ flip) * 64 + (move.to_square ^ flip)


def maia3_move(board, moves, rating):
    import numpy as np
    tokens = np.zeros((1, 64, 12), dtype=np.float32)
    for square, piece in (board if board.turn else board.mirror()).piece_map().items():
        tokens[0, square, piece.piece_type - 1 + (0 if piece.color else 6)] = 1
    elo = np.array([rating], dtype=np.float32)
    logits, = session().run(['logits_move'], {'tokens': tokens, 'elo_self': elo, 'elo_oppo': elo})
    return max(moves, key=lambda m: logits[0, policy_index(m, board.turn)])


if __name__ == '__main__':
    download(MODEL_DIR, ASSETS)
