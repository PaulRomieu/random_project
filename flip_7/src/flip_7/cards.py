"""Card classes and enums for Flip 7 game."""

from dataclasses import dataclass
from enum import Enum


class ModifierType(Enum):
    """Types of modifier cards."""
    PLUS_2 = 2
    PLUS_4 = 4
    PLUS_6 = 6
    PLUS_8 = 8
    PLUS_10 = 10
    TIMES_2 = "x2"


class ActionType(Enum):
    """Types of action cards."""
    FREEZE = "freeze"
    FLIP_THREE = "flip_three"
    SECOND_CHANCE = "second_chance"


@dataclass(frozen=True)
class NumberCard:
    """A number card with value 0-12."""
    value: int

    def __str__(self) -> str:
        return f"Number({self.value})"


@dataclass(frozen=True)
class ModifierCard:
    """A modifier card (+2, +4, +6, +8, +10, or x2)."""
    modifier: ModifierType

    def __str__(self) -> str:
        if self.modifier == ModifierType.TIMES_2:
            return "Modifier(x2)"
        return f"Modifier(+{self.modifier.value})"


@dataclass(frozen=True)
class ActionCard:
    """An action card (Freeze, Flip Three, or Second Chance)."""
    action: ActionType

    def __str__(self) -> str:
        names = {
            ActionType.FREEZE: "Freeze",
            ActionType.FLIP_THREE: "Flip Three",
            ActionType.SECOND_CHANCE: "Second Chance",
        }
        return f"Action({names[self.action]})"


# Type alias for any card
Card = NumberCard | ModifierCard | ActionCard
