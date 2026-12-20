import hashlib
import tempfile
import logging
from pathlib import Path
import server as s

logging.disable(logging.WARNING)
hashes = {
    1200:'ead4ba953f233ae732999ebc1e2b675378148527ebcfad2f0acbc5e4c224d98e',
    1500:'35ab6f20421d59e1df3b17c5a5016947af4c6761368ef84044a9a9c7619a9a00',
    1800:'0031ad7c4256b1fd09fbebd28418d644d68b26cd2a45df4967ccf5c7ec9c4965',
}
with tempfile.TemporaryDirectory() as d:
    s.SAVES = Path(d)
    for rating, digest in hashes.items():
        assert hashlib.sha256(s.MODELS[rating].read_bytes()).hexdigest() == digest
        b = s.chess.Board()
        for _ in range(4):
            moves = [m.uci() for m in b.legal_moves]
            choice = s.choose(dict(fen=b.fen(), moves=moves, rating=rating))
            assert choice['move'] in moves
            b.push_uci(choice['move'])
        print('Maia', rating, [m.uci() for m in b.move_stack])
        s.save_game(dict(version=4,bot='b',rating=rating,board=[None]*64,events=[],loadouts={}))
    for rating in (*s.MAIA3, s.WARLORD):
        b = s.chess.Board()
        for _ in range(2):
            moves = [m.uci() for m in b.legal_moves]
            choice = s.choose(dict(fen=b.fen(), moves=moves, rating=rating))
            assert choice['move'] in moves
            b.push_uci(choice['move'])
        print(rating, b.move_stack)
        s.save_game(dict(version=4,bot='b',rating=rating,board=[None]*64,events=[],loadouts={}))
    mate = s.chess.Board('7k/5Q2/6K1/8/8/8/8/8 w - - 0 1')
    answer = s.choose(dict(fen=mate.fen(), moves=[m.uci() for m in mate.legal_moves], rating=s.WARLORD))
    mate.push_uci(answer['move'])
    assert mate.is_checkmate(), answer
    assert {g['rating'] for g in s.list_games()} == {*hashes, *s.MAIA3, s.WARLORD}
    try:
        s.choose(dict(rating=1600))
        raise AssertionError('Unexpected model')
    except ValueError:
        pass

# The same bundled weights must accept file-based castling rights and
# king-to-rook commands, including a castle with a stationary king.
for board in (s.chess.Board.from_chess960_pos(137),
              s.chess.Board('4k3/8/8/8/8/8/8/6KR w H - 0 1', chess960=True)):
    moves = [m.uci() for m in board.legal_moves]
    if len(board.piece_map()) == 3:
        assert 'g1h1' in moves
        moves = ['g1h1']
    result = s.choose(dict(fen=board.shredder_fen(), chess960=True, moves=moves))
    assert result.get('move') in moves, result
    print('Maia Chess960', result['move'])
