import server as s
import logging
logging.disable(logging.WARNING)
for fen in ['rnbqkbnr/ppp1pppp/8/3P4/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 2','rnbqkbnr/ppp1pppp/8/3p4/4p3/8/PPPP1PPP/RNBQKBNR w KQkq - 0 3']:
 b=s.chess.Board(fen)
 assert not b.is_valid()
 for i in range(6):
  allowed=[m.uci() for m in b.legal_moves]
  answer=s.choose(dict(fen=b.fen(),moves=allowed))
  assert answer['move'] in allowed
  b.push_uci(answer['move'])
 print('Maia:',b.variation_san([]),[m.uci() for m in b.move_stack])
assert not s.model_compatible(s.chess.Board(None))
