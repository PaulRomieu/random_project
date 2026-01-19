"""Deck class for Flip 7 game."""

import random

from .cards import (
    Card,
    NumberCard,
    ModifierCard,
    ActionCard,
    ModifierType,
    ActionType,
)


class DeckExhaustedException(Exception):
    """Raised when both the draw pile and discard pile are empty."""

    pass


class Deck:
    """
    The card deck for Flip 7.

    Card Distribution (94 total):
    - Numbers: 1×0, 1×1, 2×2, 3×3, ... 12×12
    - Modifiers: 1 each of +2, +4, +6, +8, +10, x2
    - Actions: 3× Freeze, 3× Flip Three, 3× Second Chance
    """

    def __init__(self):
        """Create a full 94-card deck, shuffled."""
        self.cards: list[Card] = []
        self.discard_pile: list[Card] = []

        # Tracking for fast probability/EV calculations
        # number_counts[v] = how many cards with value v are in draw pile
        self._number_counts: list[int] = [0] * 13
        self._number_sum: int = 0  # Sum of all number card values in draw pile
        self._number_total: int = 0  # Total number cards in draw pile

        # Track non-number cards for accurate probability calculations
        self._modifier_count: int = 0
        self._modifier_sum: int = 0  # Sum of additive modifiers (+2,+4,+6,+8,+10)
        self._has_times_2: bool = False
        self._action_count: int = 0

        self._build_deck()
        self.shuffle()

    def _build_deck(self) -> None:
        """Build the deck with correct card distribution."""
        # Number cards: N copies of card with value N (0-12)
        for value in range(13):
            count = value if value > 0 else 1  # 1 copy of 0, N copies of N
            self.cards.extend(NumberCard(value) for _ in range(count))
            self._number_counts[value] = count
            self._number_sum += value * count
            self._number_total += count

        # Modifier cards: 1 each
        for mod_type in ModifierType:
            self.cards.append(ModifierCard(mod_type))
            self._modifier_count += 1
            if mod_type == ModifierType.TIMES_2:
                self._has_times_2 = True
            else:
                self._modifier_sum += mod_type.value  # +2, +4, +6, +8, +10

        # Action cards: 3 each
        for action_type in ActionType:
            self.cards.extend(ActionCard(action_type) for _ in range(3))
            self._action_count += 3

    def shuffle(self) -> None:
        """Shuffle the draw pile."""
        random.shuffle(self.cards)

    def draw(self) -> Card:
        """
        Draw and return the top card.

        Raises:
            IndexError: If deck is empty (caller should check is_empty first)
        """
        card = self.cards.pop()
        # Update tracking based on card type
        if isinstance(card, NumberCard):
            self._number_counts[card.value] -= 1
            self._number_sum -= card.value
            self._number_total -= 1
        elif isinstance(card, ModifierCard):
            self._modifier_count -= 1
            if card.modifier == ModifierType.TIMES_2:
                self._has_times_2 = False
            else:
                self._modifier_sum -= card.modifier.value
        elif isinstance(card, ActionCard):
            self._action_count -= 1
        return card

    def discard(self, card: Card) -> None:
        """Add a card to the discard pile."""
        self.discard_pile.append(card)

    def discard_many(self, cards: list[Card]) -> None:
        """Add multiple cards to the discard pile."""
        self.discard_pile.extend(cards)

    def reshuffle(self) -> None:
        """Shuffle the discard pile back into the draw pile."""
        # Restore tracking from discarded cards
        for card in self.discard_pile:
            if isinstance(card, NumberCard):
                self._number_counts[card.value] += 1
                self._number_sum += card.value
                self._number_total += 1
            elif isinstance(card, ModifierCard):
                self._modifier_count += 1
                if card.modifier == ModifierType.TIMES_2:
                    self._has_times_2 = True
                else:
                    self._modifier_sum += card.modifier.value
            elif isinstance(card, ActionCard):
                self._action_count += 1

        self.cards.extend(self.discard_pile)
        self.discard_pile.clear()
        self.shuffle()

    def is_empty(self) -> bool:
        """Check if the draw pile is empty."""
        return len(self.cards) == 0

    def __len__(self) -> int:
        """Return the number of cards in the draw pile."""
        return len(self.cards)

    def remove(self, card: Card) -> None:
        """Remove a specific card from the draw pile (updates tracking)."""
        self.cards.remove(card)
        if isinstance(card, NumberCard):
            self._number_counts[card.value] -= 1
            self._number_sum -= card.value
            self._number_total -= 1

    def get_number_count(self, value: int) -> int:
        """Get count of number cards with given value remaining in draw pile."""
        return self._number_counts[value]

    def get_safe_card_stats(self, player_values: set[int]) -> tuple[int, int]:
        """Get sum and count of safe number cards (values not in player_values).

        Returns:
            (sum_of_safe_values, count_of_safe_cards)
        """
        unsafe_sum = sum(v * self._number_counts[v] for v in player_values)
        unsafe_count = sum(self._number_counts[v] for v in player_values)
        return (
            self._number_sum + self._modifier_sum + self._action_count * 8 - unsafe_sum,
            self._number_total - unsafe_count,
        )

    def get_bust_card_count(self, player_values: set[int]) -> int:
        """Get count of cards that would cause a bust (duplicates of player's values)."""
        return sum(self._number_counts[v] for v in player_values)

    def get_card_distribution(self, player_values: set[int]) -> dict:
        """
        Get detailed card distribution for probability calculations.

        Args:
            player_values: Set of number values the player already has (would bust)

        Returns:
            Dict with counts and values for each card category
        """
        safe_sum, safe_count = self.get_safe_card_stats(player_values)
        bust_count = self.get_bust_card_count(player_values)

        return {
            "total": len(self.cards),
            "safe_numbers": safe_count,
            "safe_number_sum": safe_sum,
            "bust_numbers": bust_count,
            "modifiers": self._modifier_count,
            "modifier_sum": self._modifier_sum,  # Sum of additive modifiers
            "has_times_2": self._has_times_2,
            "actions": self._action_count,
        }
