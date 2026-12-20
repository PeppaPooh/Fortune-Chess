import tempfile
from time import monotonic
import logging
from pathlib import Path
import server as s

logging.disable(logging.WARNING)
with tempfile.TemporaryDirectory() as d:
    s.SAVES = Path(d)
    for rating in (*s.MAIA3, s.WARLORD):
        b = s.chess.Board()
        start = monotonic()
        for _ in range(2):
            moves = [m.uci() for m in b.legal_moves]
            choice = s.choose(dict(fen=b.fen(), moves=moves, rating=rating))
            assert choice['move'] in moves
            b.push_uci(choice['move'])
        print(rating, b.move_stack, f'{(monotonic() - start) / 2:.3f} s/move including startup')
        s.save_game(dict(version=4,bot='b',rating=rating,board=[None]*64,events=[],loadouts={}))
    mate = s.chess.Board('7k/5Q2/6K1/8/8/8/8/8 w - - 0 1')
    answer = s.choose(dict(fen=mate.fen(), moves=[m.uci() for m in mate.legal_moves], rating=s.WARLORD))
    mate.push_uci(answer['move'])
    assert mate.is_checkmate(), answer
    assert {g['rating'] for g in s.list_games()} == {*s.MAIA3, s.WARLORD}
    try:
        s.choose(dict(rating=1600))
        raise AssertionError('Unexpected model')
    except ValueError:
        pass

# The bundled policy must accept file-based castling rights and
# king-to-rook commands, including a castle with a stationary king.
for board in (s.chess.Board.from_chess960_pos(137),
              s.chess.Board('4k3/8/8/8/8/8/8/6KR w H - 0 1', chess960=True)):
    moves = [m.uci() for m in board.legal_moves]
    if len(board.piece_map()) == 3:
        assert 'g1h1' in moves
        moves = ['g1h1']
    for level in (1500, s.WARLORD):
        result = s.choose(dict(fen=board.shredder_fen(), chess960=True, moves=moves, rating=level))
        assert result.get('move') in moves, result
        print(level, 'Chess960', result['move'])
