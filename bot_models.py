"""Pinned CPU opponents. Only the staging command accesses the network."""
from functools import lru_cache
from pathlib import Path
import sys

from opening_books import download

MODEL_DIR = Path(__file__).resolve().parent / ('models' if getattr(sys, 'frozen', False) else 'build/models')
MAIA3 = (600, 1000, 1200, 1500, 1800, 2000, 2400)
WARLORD = 'lc0'
HUMAN = 'maia3-5m.fp32.onnx'
LEELA = 'lc0-791556.pb.gz'
ASSETS = {
    HUMAN: ('https://huggingface.co/bqrio/maia3-onnx/resolve/main/' + HUMAN,
            '02944645ab2454f628aa814887e5d4bdcd1b4f58b1aed6cfdbd1bbfbc55b7e4a'),
    LEELA: ('https://github.com/LeelaChessZero/lc0/releases/download/v0.31.2/lc0-v0.31.2-windows-cpu-openblas.zip',
            'b1c7047582a8ad37620849bf328935cb46f2ccbbecb7f2696c30c6b913ed690d'),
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


def network_bytes(url, data):
    # The upstream CPU release includes network 791556. Read only that data
    # member in memory. The executable and libraries are never extracted.
    from io import BytesIO
    from zipfile import ZipFile

    if not url.endswith('.zip'):
        return data
    with ZipFile(BytesIO(data)) as archive:
        weights, = [f for f in archive.infolist() if f.filename.endswith('.pb.gz') and f.file_size < 32*1024*1024]
        print(f'Reading {weights.filename}')
        return archive.read(weights)


if __name__ == '__main__':
    download(MODEL_DIR, ASSETS, network_bytes)
