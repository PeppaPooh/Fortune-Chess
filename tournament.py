"""Optional paired game measurements with staged assets. Emit one JSON row per game."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path
import random
import subprocess
from unittest.mock import patch

import bot_models
import server


def game(config, temperature):
    random.seed(config['seed'])
    totals = {side: Counter() for side in 'wb'}
    driver = Path(__file__).with_suffix('.cjs')
    with subprocess.Popen(['node', str(driver), json.dumps(config)], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as process:
        for line in process.stdout:
            event = json.loads(line)
            if 'outcome' in event:
                if process.wait(timeout=5):
                    raise RuntimeError('Game driver failed')
                return dict(**config, **event, temperature=temperature, counts=totals)
            data = event['body']
            board, moves, rating, _ = server.parse_choice(data)
            counts = totals['w' if board.turn else 'b']
            phase = 'swift' if event['swift'] else 'ordinary'
            counts[phase] += 1
            if server.model_compatible(board):
                eligible = moves.intersection(m.uci() for m in board.legal_moves)
                counts[phase + '_moves'] += len(moves)
                counts[phase + '_excluded'] += len(moves - eligible)
            else:
                counts[phase + '_invalid_position'] += 1
            if data['bookUntil'] and rating != server.WARLORD:
                counts['book_attempts'] += 1
            # Optional temperature applies only to this benchmark process.
            policy = partial(bot_models.maia3_move, temperature=temperature)
            with patch.object(server, 'maia3_move', policy):
                answer = server.choose(data)
            if answer.get('fallback'):
                counts[phase + '_fallback'] += 1
            if answer.get('source') == 'book':
                counts['book_hits'] += 1
            print(json.dumps(answer), file=process.stdin, flush=True)
    raise RuntimeError('Game driver ended without a result')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=17)
    parser.add_argument('--pairs', type=int, default=1)
    parser.add_argument('--limit', type=int, default=200)
    parser.add_argument('--levels', nargs='+', default=['600', '1000'],
                        choices=[str(n) for n in (*server.MAIA3, server.WARLORD)])
    parser.add_argument('--temperature', type=float, default=1.0)
    parser.add_argument('--mode', choices=['standard', '960', 'both'], default='both')
    args = parser.parse_args()
    levels = [n if n == server.WARLORD else int(n) for n in args.levels]
    if len(levels) < 2 or min(args.limit, args.pairs) < 1:
        parser.error('Need two or more levels and positive pairs and limit')
    for seed in range(args.seed, args.seed + args.pairs):
        for a, b in zip(levels, levels[1:]):
            for layout in [None, random.Random(seed).randrange(960)]:
                if args.mode != 'both' and (args.mode == '960') != (layout is not None):
                    continue
                for fortune in (False, True):
                    for books in ([False, True] if layout is None else [False]):
                        for white, black in [(a, b), (b, a)]:
                            config = dict(seed=seed, layout=layout, fortune=fortune, books=books,
                                          levels=dict(w=white, b=black), limit=args.limit)
                            print(json.dumps(game(config, args.temperature)), flush=True)


if __name__ == '__main__':
    main()
