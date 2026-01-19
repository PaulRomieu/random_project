"""Tests for Player class."""

import pytest
from src.flip_7.cards import NumberCard, ModifierCard, ActionCard, ModifierType, ActionType
from src.flip_7.player import Player
from src.flip_7.strategy import SimpleStrategy


class TestPlayer:
    """Tests for Player class."""

    @pytest.fixture
    def player(self):
        """Create a test player."""
        return Player(name="Test", strategy=SimpleStrategy())

    def test_player_creation(self, player):
        """Test player is created with correct defaults."""
        assert player.name == "Test"
        assert player.total_score == 0
        assert player.is_active
        assert len(player.number_cards) == 0
        assert len(player.modifier_cards) == 0
        assert player.second_chance is None

    def test_add_number(self, player):
        """Test adding a number card."""
        card = NumberCard(5)
        player.add_number(card)

        assert len(player.number_cards) == 1
        assert player.number_cards[0] == card
        assert player.has_number(5)

    def test_has_number_detects_duplicate(self, player):
        """Test has_number detects duplicates."""
        player.add_number(NumberCard(5))
        assert player.has_number(5)
        assert not player.has_number(6)

    def test_add_modifier(self, player):
        """Test adding a modifier card."""
        card = ModifierCard(ModifierType.PLUS_4)
        player.add_modifier(card)

        assert len(player.modifier_cards) == 1
        assert player.modifier_cards[0] == card

    def test_calculate_score_empty(self, player):
        """Test score with no cards."""
        assert player.calculate_score() == 0

    def test_calculate_score_numbers_only(self, player):
        """Test score calculation with only number cards."""
        player.number_cards = [NumberCard(3), NumberCard(7), NumberCard(11)]
        assert player.calculate_score() == 21  # 3 + 7 + 11

    def test_calculate_score_with_additive_modifier(self, player):
        """Test score with additive modifier."""
        player.number_cards = [NumberCard(5), NumberCard(10)]
        player.modifier_cards = [ModifierCard(ModifierType.PLUS_6)]
        assert player.calculate_score() == 21  # 5 + 10 + 6

    def test_calculate_score_with_x2_modifier(self, player):
        """Test score with x2 modifier."""
        player.number_cards = [NumberCard(5), NumberCard(10)]
        player.modifier_cards = [ModifierCard(ModifierType.TIMES_2)]
        assert player.calculate_score() == 30  # (5 + 10) * 2

    def test_calculate_score_with_both_modifiers(self, player):
        """Test score with x2 and additive modifiers."""
        player.number_cards = [NumberCard(5), NumberCard(10)]
        player.modifier_cards = [
            ModifierCard(ModifierType.TIMES_2),
            ModifierCard(ModifierType.PLUS_4),
        ]
        # (5 + 10) * 2 + 4 = 34
        assert player.calculate_score() == 34

    def test_calculate_score_multiple_x2_no_stack(self, player):
        """Test that multiple x2 modifiers do NOT stack (intentional design)."""
        player.number_cards = [NumberCard(5), NumberCard(10)]
        player.modifier_cards = [
            ModifierCard(ModifierType.TIMES_2),
            ModifierCard(ModifierType.TIMES_2),
        ]
        # Multiple x2 should NOT stack: (5 + 10) * 2 = 30, NOT (5 + 10) * 4
        assert player.calculate_score() == 30

    def test_calculate_score_flip_7_bonus(self, player):
        """Test Flip 7 bonus is added."""
        player.number_cards = [NumberCard(i) for i in range(7)]
        # Sum = 0+1+2+3+4+5+6 = 21, plus 15 bonus = 36
        assert player.calculate_score() == 36

    def test_has_flip_7_false(self, player):
        """Test has_flip_7 returns False with fewer than 7 cards."""
        player.number_cards = [NumberCard(i) for i in range(6)]
        assert not player.has_flip_7()

    def test_has_flip_7_true(self, player):
        """Test has_flip_7 returns True with 7 cards."""
        player.number_cards = [NumberCard(i) for i in range(7)]
        assert player.has_flip_7()

    def test_stay(self, player):
        """Test stay sets player inactive and banks score."""
        player.number_cards = [NumberCard(10), NumberCard(5)]
        player.stay()

        assert not player.is_active
        assert player.get_round_score() == 15

    def test_freeze(self, player):
        """Test freeze sets player inactive."""
        player.number_cards = [NumberCard(8)]
        player.freeze()

        assert not player.is_active
        assert player.get_round_score() == 8

    def test_bust(self, player):
        """Test bust sets score to 0."""
        player.number_cards = [NumberCard(10), NumberCard(5)]
        player.bust()

        assert not player.is_active
        assert player.get_round_score() == 0

    def test_reset_for_round(self, player):
        """Test reset clears all round state."""
        player.add_number(NumberCard(5))
        player.add_modifier(ModifierCard(ModifierType.PLUS_2))
        player.second_chance = ActionCard(ActionType.SECOND_CHANCE)
        player.is_active = False

        player.reset_for_round()

        assert player.is_active
        assert len(player.number_cards) == 0
        assert len(player.modifier_cards) == 0
        assert not player.has_number(5)
        assert player.second_chance is None
