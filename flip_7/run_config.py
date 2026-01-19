#!/usr/bin/env python3
"""Run Flip 7 games from a simple JSON config file."""

import json
import random
import sys
from collections import Counter
from pathlib import Path

from src.flip_7.game import Game, Player
from src.flip_7.logger import GameLogger
from src.flip_7.strategy import (
    SimpleStrategy,
    OptimizedEVStrategy,
    EVStrategy,
)


# Map strategy names to classes
STRATEGIES = {
    "Simple": SimpleStrategy,
    "OptimizedEV": OptimizedEVStrategy,
    "EV": EVStrategy,
}


def load_config(path: str) -> dict:
    """Load configuration from JSON file."""
    with open(path) as f:
        return json.load(f)


def create_player(player_config: dict) -> Player:
    """Create a player from config."""
    name = player_config["name"]
    strategy_name = player_config.get("strategy", "Simple")
    params = player_config.get("params", {})

    if strategy_name not in STRATEGIES:
        raise ValueError(
            f"Unknown strategy: {strategy_name}. Available: {list(STRATEGIES.keys())}"
        )

    strategy = STRATEGIES[strategy_name](**params)
    return Player(name=name, strategy=strategy)


def run_games(config: dict) -> Counter[str]:
    """Run games based on config and return win counts."""
    num_games = config.get("games", 100)
    winning_score = config.get("winning_score", 200)
    seed = config.get("seed")
    verbose = config.get("verbose", False)

    if seed is not None:
        random.seed(seed)

    players_config = config["players"]
    win_counts: Counter[str] = Counter()

    for game_num in range(1, num_games + 1):
        if not verbose:
            print(f"\rGame {game_num}/{num_games}", end="")

        players = [create_player(p) for p in players_config]
        game = Game(
            players=players,
            logger=GameLogger(verbose=verbose),
            winning_score=winning_score,
        )
        winner = game.play()
        win_counts[winner.name] += 1

    if not verbose:
        print()

    return win_counts


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python run_config.py <config.json>")
        print("\nExample config.json:")
        print(
            json.dumps(
                {
                    "games": 1000,
                    "winning_score": 200,
                    "players": [
                        {"name": "Alice", "strategy": "Simple"},
                        {"name": "Bob", "strategy": "OptimizedEV"},
                        {
                            "name": "Charlie",
                            "strategy": "OptimizedEV",
                            "params": {"base_risk": 2.5},
                        },
                    ],
                },
                indent=2,
            )
        )
        return 1

    config_path = sys.argv[1]
    if not Path(config_path).exists():
        print(f"Error: Config file not found: {config_path}")
        return 1

    config = load_config(config_path)
    print(f"Running {config.get('games', 100)} games...\n")

    win_counts = run_games(config)

    print("\n=== Results ===")
    total = sum(win_counts.values())
    for name, wins in win_counts.most_common():
        print(f"  {name}: {wins} wins ({100 * wins / total:.1f}%)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
