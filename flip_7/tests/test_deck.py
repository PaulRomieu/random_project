"""Tests for Deck class."""

from src.flip_7.cards import NumberCard, ModifierCard, ActionCard, ActionType
from src.flip_7.deck import Deck


class TestDeck:
    """Tests for Deck class."""

    def test_deck_creation(self):
        """Test deck is created with 94 cards."""
        deck = Deck()
        assert len(deck) == 94

    def test_deck_number_card_distribution(self):
        """Test correct number card distribution."""
        deck = Deck()

        counts = {}
        for card in deck.cards:
            if isinstance(card, NumberCard):
                counts[card.value] = counts.get(card.value, 0) + 1

        # Verify: 1×0, 1×1, 2×2, 3×3, ... 12×12
        assert counts.get(0, 0) == 1
        assert counts.get(1, 0) == 1
        for value in range(2, 13):
            assert counts.get(value, 0) == value, f"Expected {value} copies of {value}"

    def test_deck_modifier_card_distribution(self):
        """Test correct modifier card distribution."""
        deck = Deck()
        modifiers = [c for c in deck.cards if isinstance(c, ModifierCard)]
        assert len(modifiers) == 6  # +2, +4, +6, +8, +10, x2

    def test_deck_action_card_distribution(self):
        """Test correct action card distribution."""
        deck = Deck()

        action_counts = {}
        for card in deck.cards:
            if isinstance(card, ActionCard):
                action_counts[card.action] = action_counts.get(card.action, 0) + 1

        assert action_counts.get(ActionType.FREEZE, 0) == 3
        assert action_counts.get(ActionType.FLIP_THREE, 0) == 3
        assert action_counts.get(ActionType.SECOND_CHANCE, 0) == 3

    def test_draw(self):
        """Test drawing a card."""
        deck = Deck()
        initial_count = len(deck)
        card = deck.draw()

        assert card is not None
        assert len(deck) == initial_count - 1

    def test_discard(self):
        """Test discarding a card."""
        deck = Deck()
        card = deck.draw()
        deck.discard(card)

        assert len(deck.discard_pile) == 1
        assert deck.discard_pile[0] == card

    def test_is_empty(self):
        """Test is_empty check."""
        deck = Deck()
        assert not deck.is_empty()

        while len(deck) > 0:
            deck.draw()

        assert deck.is_empty()

    def test_reshuffle(self):
        """Test reshuffling discard pile back into deck."""
        deck = Deck()

        for _ in range(10):
            deck.discard(deck.draw())

        assert len(deck.discard_pile) == 10
        assert len(deck) == 84

        deck.reshuffle()

        assert len(deck.discard_pile) == 0
        assert len(deck) == 94
