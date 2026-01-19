"""Logging system for Flip 7 game."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .cards import Card, ActionCard


@dataclass
class LogEntry:
    """A single log entry for a game event."""

    round: int
    event: str
    player: str | None
    details: str


class LoggerProtocol(Protocol):
    """Protocol for game loggers."""

    def round_start(self, round_num: int, dealer: str) -> None: ...
    def deal(self, player: str, card: "Card") -> None: ...
    def hit(self, player: str, card: "Card") -> None: ...
    def stay(self, player: str, score: int, reason: str | None = None) -> None: ...
    def bust(self, player: str, card: "Card") -> None: ...
    def flip_7(self, player: str) -> None: ...
    def action(self, source: str, target: str, action: "ActionCard") -> None: ...
    def second_chance_used(self, player: str, card: "Card") -> None: ...
    def round_end(self, scores: dict[str, int], totals: dict[str, int]) -> None: ...
    def game_end(self, winner: str, final_scores: dict[str, int]) -> None: ...


class NullLogger:
    """A no-op logger for maximum performance in batch simulations."""

    __slots__ = ()

    def round_start(self, round_num: int, dealer: str) -> None:
        pass

    def deal(self, player: str, card: "Card") -> None:
        pass

    def hit(self, player: str, card: "Card") -> None:
        pass

    def stay(self, player: str, score: int, reason: str | None = None) -> None:
        pass

    def bust(self, player: str, card: "Card") -> None:
        pass

    def flip_7(self, player: str) -> None:
        pass

    def action(self, source: str, target: str, action: "ActionCard") -> None:
        pass

    def second_chance_used(self, player: str, card: "Card") -> None:
        pass

    def round_end(self, scores: dict[str, int], totals: dict[str, int]) -> None:
        pass

    def game_end(self, winner: str, final_scores: dict[str, int]) -> None:
        pass


class GameLogger:
    """Logs game events for play-by-play tracking."""

    def __init__(self, verbose: bool = True):
        self.entries: list[LogEntry] = []
        self.verbose = verbose
        self._current_round = 0

    def _log(self, event: str, player: str | None, details: str) -> None:
        """Internal method to create and store a log entry."""
        entry = LogEntry(
            round=self._current_round,
            event=event,
            player=player,
            details=details,
        )
        self.entries.append(entry)
        if self.verbose:
            self._print_entry(entry)

    def _print_entry(self, entry: LogEntry) -> None:
        """Print a log entry to console."""
        if entry.player:
            print(f"  {entry.player}: {entry.event} - {entry.details}")
        else:
            print(f"  {entry.event}: {entry.details}")

    def round_start(self, round_num: int, dealer: str) -> None:
        """Log the start of a new round."""
        self._current_round = round_num
        if self.verbose:
            print(f"\n[Round {round_num}] Dealer: {dealer}")

    def deal(self, player: str, card: "Card") -> None:
        """Log a card dealt during initial deal phase."""
        self._log("DEAL", player, f"receives {card}")

    def hit(self, player: str, card: "Card") -> None:
        """Log a player hitting (drawing a card)."""
        self._log("HIT", player, f"draws {card}")

    def stay(self, player: str, score: int, reason: str | None = None) -> None:
        """Log a player staying with their current score."""
        details = f"banks {score} points"
        if reason:
            details += f" ({reason})"
        self._log("STAY", player, details)

    def bust(self, player: str, card: "Card") -> None:
        """Log a player busting on a duplicate card."""
        self._log("BUST", player, f"on {card}!")

    def flip_7(self, player: str) -> None:
        """Log a player achieving Flip 7."""
        self._log("FLIP 7", player, "achieves 7 unique numbers! (+15 bonus)")

    def action(self, source: str, target: str, action: "ActionCard") -> None:
        """Log an action card being played."""
        self._log("ACTION", source, f"plays {action} on {target}")

    def second_chance_used(self, player: str, card: "Card") -> None:
        """Log Second Chance preventing a bust."""
        self._log("SECOND CHANCE", player, f"prevents bust on {card}")

    def round_end(self, scores: dict[str, int], totals: dict[str, int]) -> None:
        """Log the end of a round with scores."""
        if self.verbose:
            scores_str = ", ".join(f"{p}={s}" for p, s in scores.items())
            totals_str = ", ".join(f"{p}={t}" for p, t in totals.items())
            print(f"[Round {self._current_round} End]")
            print(f"  Round Scores: {scores_str}")
            print(f"  Total Scores: {totals_str}")

    def game_end(self, winner: str, final_scores: dict[str, int]) -> None:
        """Log the end of the game."""
        if self.verbose:
            print(f"\n{'=' * 50}")
            print(f"GAME OVER! Winner: {winner}")
            scores_str = ", ".join(f"{p}={s}" for p, s in final_scores.items())
            print(f"Final Scores: {scores_str}")
            print(f"{'=' * 50}")

    def print_summary(self) -> None:
        """Print a summary of all logged events."""
        print("\n=== Game Summary ===")
        current_round = -1
        for entry in self.entries:
            if entry.round != current_round:
                current_round = entry.round
                print(f"\nRound {current_round}:")
            self._print_entry(entry)
