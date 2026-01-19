"""Player class for Flip 7 game."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .cards import Card, NumberCard, ModifierCard, ActionCard, ModifierType

if TYPE_CHECKING:
    from .strategy import Strategy


@dataclass
class Player:
    """A player in the Flip 7 game."""

    name: str
    strategy: "Strategy"
    total_score: int = 0

    # Current round state
    number_cards: list[NumberCard] = field(default_factory=list)
    modifier_cards: list[ModifierCard] = field(default_factory=list)
    second_chance: ActionCard | None = None

    # Status flags
    is_active: bool = True
    _round_score: int = 0
    _number_values: set[int] = field(default_factory=set)  # Cached for O(1) bust checks

    # Score caching
    _cached_score: int | None = field(default=None, repr=False)
    _number_sum: int = field(default=0, repr=False)  # Running sum for O(1) score calc
    _additive_bonus: int = field(default=0, repr=False)
    _has_times_2: bool = field(default=False, repr=False)

    def has_number(self, value: int) -> bool:
        """Check if player already has a number card with this value."""
        return value in self._number_values

    def get_number_values(self) -> set[int]:
        """Get the set of number card values the player has.

        Note: Returns the internal set for performance. Do not modify!
        """
        return self._number_values

    def add_number(self, card: NumberCard) -> None:
        """Add a number card (caller should check has_number first)."""
        self.number_cards.append(card)
        self._number_values.add(card.value)
        self._number_sum += card.value
        self._cached_score = None  # Invalidate cache

    def add_modifier(self, card: ModifierCard) -> None:
        """Add a modifier card to the player's collection."""
        self.modifier_cards.append(card)
        if card.modifier == ModifierType.TIMES_2:
            self._has_times_2 = True
        else:
            self._additive_bonus += card.modifier.value
        self._cached_score = None  # Invalidate cache

    def calculate_score(self) -> int:
        """
        Calculate the current round score.

        Formula: (sum of numbers) * (2 if x2 else 1) + additive modifiers + (15 if flip 7)

        Note: Multiple x2 modifiers do NOT stack. Having two or more x2 cards
        applies the same ×2 multiplier as having one (intentional design).
        """
        # Check if cache is valid (length matches means cards added via add_number)
        cache_valid = self._cached_score is not None and len(self.number_cards) == len(
            self._number_values
        )

        if cache_valid:
            return self._cached_score

        # Fallback: compute from scratch (handles direct assignment in tests)
        has_times_2 = False
        additive_bonus = 0
        for mod in self.modifier_cards:
            if mod.modifier == ModifierType.TIMES_2:
                has_times_2 = True
            else:
                additive_bonus += mod.modifier.value

        if not self.number_cards:
            return additive_bonus

        total = sum(c.value for c in self.number_cards)
        if has_times_2:
            total *= 2
        total += additive_bonus

        if len(self.number_cards) >= 7:  # Flip 7 bonus
            total += 15

        return total

    def has_flip_7(self) -> bool:
        """Check if player has 7 unique number cards."""
        return len(self.number_cards) >= 7

    def _deactivate(self, score: int) -> None:
        """Deactivate player and lock in their score."""
        self._round_score = score
        self.is_active = False

    def stay(self) -> None:
        """Player voluntarily stops playing."""
        self._deactivate(self.calculate_score())

    def freeze(self) -> None:
        """Player is frozen by another player's Freeze card."""
        self._deactivate(self.calculate_score())

    def bust(self) -> None:
        """Player busted on a duplicate number."""
        self._deactivate(0)

    def get_round_score(self) -> int:
        """Get the player's score for the round."""
        return self.calculate_score() if self.is_active else self._round_score

    def reset_for_round(self) -> None:
        """Reset player state for a new round."""
        self.number_cards.clear()
        self.modifier_cards.clear()
        self._number_values.clear()
        self.second_chance = None
        self.is_active = True
        self._round_score = 0
        # Reset score caching
        self._cached_score = None
        self._number_sum = 0
        self._additive_bonus = 0
        self._has_times_2 = False

    def get_all_cards(self) -> list[Card]:
        """Get all cards the player has (for discarding at round end)."""
        cards: list[Card] = [*self.number_cards, *self.modifier_cards]
        if self.second_chance:
            cards.append(self.second_chance)
        return cards
