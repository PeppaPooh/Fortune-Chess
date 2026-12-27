"""Pinned Maia-3 policy. Only the staging command accesses the network."""
from functools import lru_cache
from pathlib import Path
import math
import random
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


class InferenceError(RuntimeError):
    """The model could not produce a usable policy."""


@lru_cache(maxsize=1)
def session():
    import onnxruntime as ort
    config = ort.SessionOptions()
    config.intra_op_num_threads = 1
    config.inter_op_num_threads = 1
    try:
        return ort.InferenceSession(str(MODEL_DIR / HUMAN), config, providers=['CPUExecutionProvider'])
    except Exception as exc:
        raise InferenceError('Cannot load Maia model') from exc


def policy_index(move, white):
    # Rank reflection puts the mover at the bottom. Promotions have a separate
    # source-file, destination-file, piece block after the 64 x 64 normal moves.
    if move.promotion:
        return 4096 + ((move.from_square % 8) * 8 + move.to_square % 8) * 4 + (5 - move.promotion)
    flip = 0 if white else 56
    return (move.from_square ^ flip) * 64 + (move.to_square ^ flip)


MAIA_TEMPERATURE = 1.0


def maia3_move(board, moves, rating, temperature=MAIA_TEMPERATURE):
    if not math.isfinite(temperature) or temperature < 0:
        raise ValueError('Maia temperature must be finite and nonnegative')
    if not moves:
        raise ValueError('Maia requires at least one candidate')
    import numpy as np
    tokens = np.zeros((1, 64, 12), dtype=np.float32)
    for square, piece in (board if board.turn else board.mirror()).piece_map().items():
        tokens[0, square, piece.piece_type - 1 + (0 if piece.color else 6)] = 1
    elo = np.array([rating], dtype=np.float32)
    model = session()
    try:
        logits, = model.run(['logits_move'], {'tokens': tokens, 'elo_self': elo, 'elo_oppo': elo})
        scores = [float(logits[0, policy_index(m, board.turn)]) for m in moves]
    except Exception as exc:
        raise InferenceError('Invalid Maia inference') from exc
    if not all(map(math.isfinite, scores)):
        raise InferenceError('Non-finite Maia policy score')
    best = max(scores)
    if temperature == 0:
        return moves[scores.index(best)]
    # Subtract the peak before exponentiation to keep softmax stable.
    weights = [math.exp((score - best) / temperature) for score in scores]
    return random.choices(moves, weights=weights, k=1)[0]


if __name__ == '__main__':
    download(MODEL_DIR, ASSETS)
