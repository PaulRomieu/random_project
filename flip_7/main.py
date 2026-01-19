#!/usr/bin/env python3
"""Simple CLI for Flip 7 game simulation.

For complex configurations and strategy comparisons, use run_config.py with a JSON config file.
"""

import argparse
import random
import sys

from src.flip_7.game import Game, Player
from src.flip_7.strategy import SimpleStrategy
from src.flip_7.logger import GameLogger


def main() -> int:
    """Run a single Flip 7 game with SimpleStrategy players."""
    parser = argparse.ArgumentParser(
        description="Flip 7 card game - Quick single game (use run_config.py for advanced options)",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )

    parser.add_argument(
        "--players",
        "-p",
        type=int,
        default=3,
        help="Number of players (3-15)",
    )
    parser.add_argument(
        "--winning-score",
        "-w",
        type=int,
        default=200,
        help="Target score to win",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        default=True,
        help="Show detailed play-by-play logs",
    )
    parser.add_argument(
        "--seed",
        "-s",
        type=int,
        default=None,
        help="Random seed for reproducibility",
    )

    args = parser.parse_args()

    # Validate inputs
    if not 3 <= args.players <= 15:
        print("Error: Number of players must be between 3 and 15", file=sys.stderr)
        return 1

    # Set seed if provided
    if args.seed is not None:
        random.seed(args.seed)

    # Create game with SimpleStrategy players
    strategy = SimpleStrategy()
    players = [
        Player(name=f"Player_{i + 1}", strategy=strategy) for i in range(args.players)
    ]

    game = Game(
        players=players,
        logger=GameLogger(verbose=args.verbose),
        winning_score=args.winning_score,
    )

    # Play the game
    winner = game.play()
    print(f"\n🎉 Winner: {winner.name}!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
