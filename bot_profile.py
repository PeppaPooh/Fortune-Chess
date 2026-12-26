"""Optional local diagnostics for staged books, policies and Stockfish 19."""
from collections import Counter
from random import seed
from statistics import median
from time import perf_counter

import server as s


def books(board, repeats=100):
    for name in sorted({name for name, digest in s.BOOKS.values()}):
        path = s.BOOK_DIR / name
        start = perf_counter()
        for _ in range(repeats):
            with s.chess.polyglot.open_reader(path) as reader:
                reader.weighted_choice(board)
        reopen = perf_counter() - start
        with s.chess.polyglot.open_reader(path) as reader:
            start = perf_counter()
            for _ in range(repeats):
                reader.weighted_choice(board)
            reuse = perf_counter() - start
        print(name, 'reopen / reuse (us per lookup)', round(reopen*1e6/repeats), round(reuse*1e6/repeats))


def engine(board, repeats=3):
    # A distinct game token asks python-chess to send ucinewgame before each
    # search. Reusing the process here does not change production behavior.
    launch, first, warm = [], [], []
    for _ in range(repeats):
        start = perf_counter()
        with s.chess.engine.SimpleEngine.popen_uci([s.stockfish_command()], timeout=10) as bot:
            assert bot.id['name'] == 'Stockfish 19'
            bot.configure({'Threads': 1, 'Hash': 64})
            bot.ping()
            launch.append(perf_counter() - start)
            for sample in (first, warm):
                start = perf_counter()
                moves = list(board.legal_moves)
                lines = bot.analyse(board, s.chess.engine.Limit(time=1), multipv=3,
                                    root_moves=moves, game=object(),
                                    info=s.chess.engine.INFO_SCORE | s.chess.engine.INFO_PV)
                assert s.warlord_move(board, moves, lines) in moves
                sample.append(perf_counter() - start)
    print('Median ready / first search / new game search (ms)',
          *(round(median(sample)*1000) for sample in (launch, first, warm)))


def policies(board, repeats=50):
    moves = list(board.legal_moves)
    for level in s.MAIA3:
        for temperature in (0, 0.5, 1, 2):
            seed(17)
            draws = Counter(s.maia3_move(board, moves, level, temperature).uci() for _ in range(repeats))
            print(level, temperature, len(draws), 'distinct moves, most common', draws.most_common(1))


if __name__ == '__main__':
    seed(17)
    start = s.chess.Board()
    books(start)
    engine(start)
    policies(start)
