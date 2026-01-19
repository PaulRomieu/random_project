#!/usr/bin/env python3
"""CLI entry point for Flip 7 strategy benchmarking."""

import argparse
import sys
from pathlib import Path

from src.flip_7.benchmark import (
    BenchmarkRunner,
    BenchmarkSuite,
    StrategyConfig,
    STRATEGY_REGISTRY,
    format_results_tabulate,
)


def parse_range(range_str: str) -> tuple[float, float, float]:
    """Parse a range string like '0.5:2.0:0.25' into (start, end, step)."""
    parts = range_str.split(":")
    if len(parts) == 2:
        return float(parts[0]), float(parts[1]), 1.0
    elif len(parts) == 3:
        return float(parts[0]), float(parts[1]), float(parts[2])
    else:
        raise ValueError(
            f"Invalid range format: {range_str}. Use start:end or start:end:step"
        )


def parse_player_range(range_str: str) -> tuple[int, int]:
    """Parse a player range string like '2:10' into (min, max)."""
    parts = range_str.split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid player range: {range_str}. Use min:max")
    return int(parts[0]), int(parts[1])


def print_results(suite: BenchmarkSuite, output_path: str | None = None) -> None:
    """Print results to console and optionally export to CSV."""
    print("\n" + "=" * 60)
    print("BENCHMARK RESULTS")
    print("=" * 60 + "\n")

    print(format_results_tabulate(suite))

    if output_path:
        csv_path = suite.export_csv(output_path)
        print(f"\nResults exported to: {csv_path}")


def cmd_compare(args: argparse.Namespace) -> int:
    """Handle the compare subcommand."""
    try:
        strategy1 = StrategyConfig.from_string(args.strategy1)
        strategy2 = StrategyConfig.from_string(args.strategy2)
        player_range = parse_player_range(args.player_range)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"Comparing {strategy1.name} vs {strategy2.name}")
    print(f"Player range: {player_range[0]} to {player_range[1]}")
    print(f"Games per scenario: {args.games}")

    runner = BenchmarkRunner(
        games_per_scenario=args.games,
        winning_score=args.winning_score,
        seed=args.seed,
        verbose=args.verbose,
    )

    suite = runner.compare(strategy1, strategy2, player_range)
    print_results(suite, args.output)

    return 0


def cmd_grid_search(args: argparse.Namespace) -> int:
    """Handle the grid-search subcommand."""
    try:
        param_range = parse_range(args.range)
        opponent_config = StrategyConfig.from_string(args.opponent)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    if args.strategy not in STRATEGY_REGISTRY:
        print(f"Error: Unknown strategy: {args.strategy}", file=sys.stderr)
        print(
            f"Available strategies: {list(STRATEGY_REGISTRY.keys())}", file=sys.stderr
        )
        return 1

    print(f"Grid search: {args.strategy}.{args.param}")
    print(f"Range: {param_range[0]} to {param_range[1]} (step {param_range[2]})")
    print(f"Opponents: {args.opponent_count}x {opponent_config.name}")
    print(f"Games per scenario: {args.games}")

    runner = BenchmarkRunner(
        games_per_scenario=args.games,
        winning_score=args.winning_score,
        seed=args.seed,
        verbose=args.verbose,
    )

    suite = runner.grid_search(
        strategy_name=args.strategy,
        param_name=args.param,
        param_range=param_range,
        opponent_config=opponent_config,
        opponent_count=args.opponent_count,
    )
    print_results(suite, args.output)

    return 0


def cmd_tournament(args: argparse.Namespace) -> int:
    """Handle the tournament subcommand."""
    try:
        if args.strategies:
            strategies = [StrategyConfig.from_string(s) for s in args.strategies]
        else:
            # Default: all registered strategies
            strategies = [
                StrategyConfig(name=name, strategy_class=cls)
                for name, cls in STRATEGY_REGISTRY.items()
            ]
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    strategy_names = [s.name for s in strategies]
    print(f"Tournament: {', '.join(strategy_names)}")
    print(f"Players per strategy: {args.players_per_strategy}")
    print(f"Games: {args.games}")

    runner = BenchmarkRunner(
        games_per_scenario=args.games,
        winning_score=args.winning_score,
        seed=args.seed,
        verbose=args.verbose,
    )

    suite = runner.tournament(strategies, args.players_per_strategy)
    print_results(suite, args.output)

    return 0


def cmd_scaling(args: argparse.Namespace) -> int:
    """Handle the scaling subcommand."""
    try:
        strategy = StrategyConfig.from_string(args.strategy)
        player_range = parse_player_range(args.player_range)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(f"Scaling test: {strategy.name}")
    print(f"Player range: {player_range[0]} to {player_range[1]}")
    print(f"Games per scenario: {args.games}")

    runner = BenchmarkRunner(
        games_per_scenario=args.games,
        winning_score=args.winning_score,
        seed=args.seed,
        verbose=args.verbose,
    )

    suite = runner.single_strategy_scaling(strategy, player_range)
    print_results(suite, args.output)

    return 0


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Flip 7 Strategy Benchmark Framework",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Available strategies:
  Simple      - Threshold-based (params: score_threshold, card_threshold)
  OptimizedEV - Game-aware EV (params: base_risk, aggression_when_behind, caution_when_ahead)

Strategy specification format:
  "StrategyName" or "StrategyName:param1=value1,param2=value2"

Examples:
  benchmark.py compare --strategy1 Simple --strategy2 OptimizedEV --games 1000
  benchmark.py grid-search --strategy OptimizedEV --param base_risk --range 1.0:3.0:0.25
  benchmark.py tournament --games 5000 --output results.csv
        """,
    )

    # Common arguments
    common_parser = argparse.ArgumentParser(add_help=False)
    common_parser.add_argument(
        "--games",
        "-g",
        type=int,
        default=1000,
        help="Games per scenario (default: 1000)",
    )
    common_parser.add_argument(
        "--winning-score",
        "-w",
        type=int,
        default=200,
        help="Target score (default: 200)",
    )
    common_parser.add_argument(
        "--seed", "-s", type=int, default=None, help="Random seed for reproducibility"
    )
    common_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Show detailed game logs"
    )
    common_parser.add_argument(
        "--output", "-o", type=str, default=None, help="Output CSV file path"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Compare command
    compare_parser = subparsers.add_parser(
        "compare",
        parents=[common_parser],
        help="Compare two strategies with varying player counts",
    )
    compare_parser.add_argument(
        "--strategy1",
        required=True,
        help="First strategy (e.g., 'Simple' or 'OptimizedEV:base_risk=2.5')",
    )
    compare_parser.add_argument("--strategy2", required=True, help="Second strategy")
    compare_parser.add_argument(
        "--player-range",
        default="2:10",
        help="Player count range as min:max (default: 2:10)",
    )
    compare_parser.set_defaults(func=cmd_compare)

    # Grid search command
    grid_parser = subparsers.add_parser(
        "grid-search",
        parents=[common_parser],
        help="Search over parameter values for a strategy",
    )
    grid_parser.add_argument(
        "--strategy", required=True, help="Strategy name (e.g., 'OptimizedEV')"
    )
    grid_parser.add_argument(
        "--param", required=True, help="Parameter to vary (e.g., 'base_risk')"
    )
    grid_parser.add_argument(
        "--range",
        required=True,
        help="Parameter range as start:end:step (e.g., '0.5:2.0:0.25')",
    )
    grid_parser.add_argument(
        "--opponent", default="Simple", help="Opponent strategy (default: Simple)"
    )
    grid_parser.add_argument(
        "--opponent-count", type=int, default=2, help="Number of opponents (default: 2)"
    )
    grid_parser.set_defaults(func=cmd_grid_search)

    # Tournament command
    tournament_parser = subparsers.add_parser(
        "tournament",
        parents=[common_parser],
        help="Run all strategies against each other",
    )
    tournament_parser.add_argument(
        "--strategies",
        nargs="*",
        help="Strategies to include (default: all available)",
    )
    tournament_parser.add_argument(
        "--players-per-strategy",
        type=int,
        default=1,
        help="Players per strategy (default: 1)",
    )
    tournament_parser.set_defaults(func=cmd_tournament)

    # Scaling command
    scaling_parser = subparsers.add_parser(
        "scaling",
        parents=[common_parser],
        help="Test single strategy with varying player counts",
    )
    scaling_parser.add_argument("--strategy", required=True, help="Strategy to test")
    scaling_parser.add_argument(
        "--player-range",
        default="2:15",
        help="Player count range as min:max (default: 2:15)",
    )
    scaling_parser.set_defaults(func=cmd_scaling)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
