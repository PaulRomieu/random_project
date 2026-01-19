"""Tests for card classes and enums."""

import pytest
from src.flip_7.cards import (
    ModifierType,
    ActionType,
    NumberCard,
    ModifierCard,
    ActionCard,
)


class TestEnums:
    """Tests for card enums."""

    def test_modifier_type_values(self):
        """Test ModifierType enum values."""
        assert ModifierType.PLUS_2.value == 2
        assert ModifierType.PLUS_4.value == 4
        assert ModifierType.PLUS_6.value == 6
        assert ModifierType.PLUS_8.value == 8
        assert ModifierType.PLUS_10.value == 10
        assert ModifierType.TIMES_2.value == "x2"

    def test_action_type_values(self):
        """Test ActionType enum values."""
        assert ActionType.FREEZE.value == "freeze"
        assert ActionType.FLIP_THREE.value == "flip_three"
        assert ActionType.SECOND_CHANCE.value == "second_chance"


class TestNumberCard:
    """Tests for NumberCard."""

    def test_creation(self):
        """Test creating number cards."""
        card = NumberCard(5)
        assert card.value == 5

    def test_zero_card(self):
        """Test creating zero card."""
        card = NumberCard(0)
        assert card.value == 0

    def test_max_card(self):
        """Test creating max value card."""
        card = NumberCard(12)
        assert card.value == 12

    def test_string_representation(self):
        """Test string representation."""
        card = NumberCard(7)
        assert str(card) == "Number(7)"

    def test_frozen_dataclass(self):
        """Test that NumberCard is immutable."""
        card = NumberCard(5)
        with pytest.raises(Exception):  # FrozenInstanceError
            card.value = 10


class TestModifierCard:
    """Tests for ModifierCard."""

    def test_creation_additive(self):
        """Test creating additive modifier cards."""
        card = ModifierCard(ModifierType.PLUS_4)
        assert card.modifier == ModifierType.PLUS_4

    def test_creation_multiplicative(self):
        """Test creating x2 modifier card."""
        card = ModifierCard(ModifierType.TIMES_2)
        assert card.modifier == ModifierType.TIMES_2

    def test_string_representation_additive(self):
        """Test string representation of additive modifiers."""
        card = ModifierCard(ModifierType.PLUS_6)
        assert str(card) == "Modifier(+6)"

    def test_string_representation_multiplicative(self):
        """Test string representation of x2 modifier."""
        card = ModifierCard(ModifierType.TIMES_2)
        assert str(card) == "Modifier(x2)"


class TestActionCard:
    """Tests for ActionCard."""

    def test_creation(self):
        """Test creating action cards."""
        card = ActionCard(ActionType.FREEZE)
        assert card.action == ActionType.FREEZE

    def test_string_representation_freeze(self):
        """Test string representation of Freeze."""
        card = ActionCard(ActionType.FREEZE)
        assert str(card) == "Action(Freeze)"

    def test_string_representation_flip_three(self):
        """Test string representation of Flip Three."""
        card = ActionCard(ActionType.FLIP_THREE)
        assert str(card) == "Action(Flip Three)"

    def test_string_representation_second_chance(self):
        """Test string representation of Second Chance."""
        card = ActionCard(ActionType.SECOND_CHANCE)
        assert str(card) == "Action(Second Chance)"


