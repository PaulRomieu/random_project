"""Benchmark framework for comparing Flip 7 strategies."""

from __future__ import annotations

import csv
import random
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Type

from .game import Game, Player
from .logger import GameLogger
from .strategy import (
    Strategy,
    SimpleStrategy,
    OptimizedEVStrategy,
)


# Registry of available strategies
STRATEGY_REGISTRY: dict[str, Type[Strategy]] = {
    "Simple": SimpleStrategy,
    "OptimizedEV": OptimizedEVStrategy,
}


@dataclass
class StrategyConfig:
    """Configuration for a strategy instance."""

    name: str
    strategy_class: Type[Strategy]
    params: dict[str, Any] = field(default_factory=dict)

    def create_strategy(self) -> Strategy:
        """Create a strategy instance with the configured parameters."""
        return self.strategy_class(**self.params)

    def create_player(self, player_name: str | None = None) -> Player:
        """Create a player with this strategy."""
        name = player_name or self.name
        return Player(name=name, strategy=self.create_strategy())

    @classmethod
    def from_string(cls, spec: str) -> "StrategyConfig":
        """
        Parse a strategy specification string.

        Format: "StrategyName" or "StrategyName:param1=value1,param2=value2"

        Examples:
            "Simple"
            "Simple:score_threshold=30"
            "OptimizedEV:base_risk=2.5"
        """
        if ":" in spec:
            name, param_str = spec.split(":", 1)
            params = {}
            for pair in param_str.split(","):
                key, value = pair.split("=")
                # Try to convert to appropriate type
                try:
                    params[key] = float(value) if "." in value else int(value)
                except ValueError:
                    params[key] = value
        else:
            name = spec
            params = {}

        if name not in STRATEGY_REGISTRY:
            raise ValueError(
                f"Unknown strategy: {name}. Available: {list(STRATEGY_REGISTRY.keys())}"
            )

        return cls(name=name, strategy_class=STRATEGY_REGISTRY[name], params=params)


@dataclass
class BenchmarkResult:
    """Result of a single benchmark scenario."""

    scenario_name: str
    games_played: int
    player_configs: list[str]
    win_counts: dict[str, int]
    win_rates: dict[str, float]
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for CSV export."""
        return {
            "scenario_name": self.scenario_name,
            "games_played": self.games_played,
            "player_configs": "|".join(self.player_configs),
            "timestamp": self.timestamp,
            **{f"wins_{k}": v for k, v in self.win_counts.items()},
            **{f"rate_{k}": f"{v:.4f}" for k, v in self.win_rates.items()},
        }


@dataclass
class BenchmarkSuite:
    """Collection of benchmark results."""

    results: list[BenchmarkResult] = field(default_factory=list)
    name: str = "benchmark"

    def add_result(self, result: BenchmarkResult) -> None:
        """Add a result to the suite."""
        self.results.append(result)

    def export_csv(self, path: Path | str | None = None) -> Path:
        """Export results to CSV file."""
        if path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            path = Path(f"benchmark_{self.name}_{timestamp}.csv")
        else:
            path = Path(path)

        if not self.results:
            raise ValueError("No results to export")

        # Collect all unique column names
        all_keys: set[str] = set()
        for result in self.results:
            all_keys.update(result.to_dict().keys())

        fieldnames = sorted(all_keys)

        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for result in self.results:
                writer.writerow(result.to_dict())

        return path


class BenchmarkRunner:
    """Runs benchmark scenarios for strategy comparison."""

    def __init__(
        self,
        games_per_scenario: int = 1000,
        winning_score: int = 200,
        seed: int | None = None,
        verbose: bool = False,
        show_progress: bool = True,
    ):
        self.games_per_scenario = games_per_scenario
        self.winning_score = winning_score
        self.seed = seed
        self.verbose = verbose
        self.show_progress = show_progress

    def _run_games(
        self, player_configs: list[StrategyConfig], scenario_name: str
    ) -> BenchmarkResult:
        """Run multiple games with the given player configurations."""
        if self.seed is not None:
            random.seed(self.seed)

        win_counts: Counter[str] = Counter()

        for game_num in range(1, self.games_per_scenario + 1):
            if self.show_progress and not self.verbose:
                print(
                    f"  Running game {game_num}/{self.games_per_scenario}...", end="\r"
                )

            players = [
                config.create_player(f"{config.name}_{i + 1}")
                for i, config in enumerate(player_configs)
            ]
            game = Game(
                players=players,
                logger=GameLogger(verbose=self.verbose),
                winning_score=self.winning_score,
            )
            winner = game.play()

            # Extract strategy name from winner (remove the _N suffix)
            strategy_name = "_".join(winner.name.rsplit("_", 1)[:-1])
            win_counts[strategy_name] += 1

        if self.show_progress and not self.verbose:
            print()  # New line after progress

        win_rates = {
            name: count / self.games_per_scenario for name, count in win_counts.items()
        }

        config_names = [
            f"{c.name}({','.join(f'{k}={v}' for k, v in c.params.items())})"
            if c.params
            else c.name
            for c in player_configs
        ]

        return BenchmarkResult(
            scenario_name=scenario_name,
            games_played=self.games_per_scenario,
            player_configs=config_names,
            win_counts=dict(win_counts),
            win_rates=win_rates,
        )

    def compare(
        self,
        strategy1: StrategyConfig,
        strategy2: StrategyConfig,
        player_range: tuple[int, int] = (2, 10),
    ) -> BenchmarkSuite:
        """
        Compare two strategies with varying player counts.

        For each player count N, runs N/2 of each strategy (or N/2 + 1 for odd N).
        """
        suite = BenchmarkSuite(name=f"{strategy1.name}_vs_{strategy2.name}")

        for total_players in range(player_range[0], player_range[1] + 1):
            count1 = total_players // 2
            count2 = total_players - count1

            configs = [strategy1] * count1 + [strategy2] * count2
            scenario_name = f"{total_players}p_{count1}x{strategy1.name}_vs_{count2}x{strategy2.name}"

            if self.show_progress:
                print(f"\n[{scenario_name}]")

            result = self._run_games(configs, scenario_name)
            suite.add_result(result)

        return suite

    def grid_search(
        self,
        strategy_name: str,
        param_name: str,
        param_range: tuple[float, float, float],
        opponent_config: StrategyConfig,
        opponent_count: int = 2,
    ) -> BenchmarkSuite:
        """
        Grid search over a parameter range for a strategy.

        Args:
            strategy_name: Name of strategy to tune
            param_name: Parameter to vary
            param_range: (start, end, step) tuple
            opponent_config: Strategy config for opponents
            opponent_count: Number of opponent players
        """
        suite = BenchmarkSuite(name=f"grid_{strategy_name}_{param_name}")

        start, end, step = param_range
        current = start

        while current <= end + 1e-9:  # Small epsilon for float comparison
            config = StrategyConfig(
                name=f"{strategy_name}_{param_name}_{current:.2f}",
                strategy_class=STRATEGY_REGISTRY[strategy_name],
                params={param_name: current},
            )

            configs = [config] + [opponent_config] * opponent_count
            scenario_name = f"{strategy_name}({param_name}={current:.2f})_vs_{opponent_count}x{opponent_config.name}"

            if self.show_progress:
                print(f"\n[{scenario_name}]")

            result = self._run_games(configs, scenario_name)
            suite.add_result(result)

            current += step

        return suite

    def tournament(
        self, strategies: list[StrategyConfig], players_per_strategy: int = 1
    ) -> BenchmarkSuite:
        """
        Run a tournament with all strategies competing against each other.

        Args:
            strategies: List of strategy configurations
            players_per_strategy: Number of players using each strategy
        """
        suite = BenchmarkSuite(name="tournament")

        configs = strategies * players_per_strategy
        strategy_names = [s.name for s in strategies]
        scenario_name = f"tournament_{players_per_strategy}x_" + "_".join(
            strategy_names
        )

        if self.show_progress:
            print(f"\n[{scenario_name}]")

        result = self._run_games(configs, scenario_name)
        suite.add_result(result)

        return suite

    def single_strategy_scaling(
        self, strategy: StrategyConfig, player_range: tuple[int, int] = (2, 15)
    ) -> BenchmarkSuite:
        """
        Test a single strategy with varying number of players (all using same strategy).

        Useful for understanding how strategy performs with different player counts.
        """
        suite = BenchmarkSuite(name=f"scaling_{strategy.name}")

        for num_players in range(player_range[0], player_range[1] + 1):
            configs = [strategy] * num_players
            scenario_name = f"{num_players}p_all_{strategy.name}"

            if self.show_progress:
                print(f"\n[{scenario_name}]")

            result = self._run_games(configs, scenario_name)
            suite.add_result(result)

        return suite


def format_results_table(suite: BenchmarkSuite) -> str:
    """Format benchmark results as a text table."""
    if not suite.results:
        return "No results to display."

    # Collect all strategy names
    all_strategies: set[str] = set()
    for result in suite.results:
        all_strategies.update(result.win_rates.keys())

    strategies = sorted(all_strategies)

    # Build table
    lines = []
    header = ["Scenario", "Games"] + [f"{s} Win%" for s in strategies]
    lines.append(" | ".join(f"{h:>20}" for h in header))
    lines.append("-" * len(lines[0]))

    for result in suite.results:
        row = [result.scenario_name[:20], str(result.games_played)]
        for strategy in strategies:
            rate = result.win_rates.get(strategy, 0.0)
            row.append(f"{rate * 100:.1f}%")
        lines.append(" | ".join(f"{v:>20}" for v in row))

    return "\n".join(lines)


def format_results_tabulate(suite: BenchmarkSuite) -> str:
    """Format benchmark results using tabulate library for nicer output."""
    try:
        from tabulate import tabulate
    except ImportError:
        return format_results_table(suite)

    if not suite.results:
        return "No results to display."

    # Collect all strategy names
    all_strategies: set[str] = set()
    for result in suite.results:
        all_strategies.update(result.win_rates.keys())

    strategies = sorted(all_strategies)

    # Build table data
    headers = ["Scenario", "Games"] + [f"{s} Win%" for s in strategies]
    rows = []

    for result in suite.results:
        row = [result.scenario_name, result.games_played]
        for strategy in strategies:
            rate = result.win_rates.get(strategy, 0.0)
            row.append(f"{rate * 100:.1f}%")
        rows.append(row)

    return tabulate(rows, headers=headers, tablefmt="rounded_grid")
