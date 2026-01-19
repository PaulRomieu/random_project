"""Tests for Game class."""

import pytest
from src.flip_7.cards import (
    NumberCard,
    ModifierCard,
    ActionCard,
    ModifierType,
    ActionType,
)
from src.flip_7.player import Player
from src.flip_7.game import Game, MAX_ACTION_DEPTH
from src.flip_7.strategy import SimpleStrategy
from src.flip_7.logger import GameLogger


class TestGame:
    """Tests for Game class."""

    @pytest.fixture
    def game(self):
        """Create a test game with 3 players."""
        strategy = SimpleStrategy()
        players = [Player(name=f"Player_{i}", strategy=strategy) for i in range(3)]
        logger = GameLogger(verbose=False)
        return Game(players=players, logger=logger, winning_score=200)

    def test_game_creation(self, game):
        """Test game is created correctly."""
        assert len(game.players) == 3
        assert game.winning_score == 200
        assert game.round_number == 0
        assert game.dealer_index == 0

    def test_get_active_players(self, game):
        """Test get_active_players returns only active players."""
        active = game.get_active_players()
        assert len(active) == 3

        game.players[0].is_active = False
        active = game.get_active_players()
        assert len(active) == 2

    def test_get_leading_player(self, game):
        """Test get_leading_player returns highest scorer."""
        game.players[0].number_cards = [NumberCard(5)]
        game.players[1].number_cards = [NumberCard(10)]
        game.players[2].number_cards = [NumberCard(3)]

        leader = game.get_leading_player()
        assert leader == game.players[1]

    def test_get_leading_player_with_exclude(self, game):
        """Test get_leading_player excludes specified player."""
        game.players[0].number_cards = [NumberCard(5)]
        game.players[1].number_cards = [NumberCard(10)]
        game.players[2].number_cards = [NumberCard(3)]

        leader = game.get_leading_player(exclude=game.players[1])
        assert leader == game.players[0]

    def test_cards_on_table(self, game):
        """Test cards_on_table collects all player cards."""
        game.players[0].number_cards = [NumberCard(5)]
        game.players[1].modifier_cards = [ModifierCard(ModifierType.PLUS_2)]

        cards = game.cards_on_table()
        assert len(cards) == 2

    def test_calculate_bust_probability_basic(self, game):
        """Test bust probability is within valid range."""
        game.players[0].add_number(NumberCard(12))

        prob = game.calculate_bust_probability(game.players[0])
        assert 0 <= prob <= 1

    def test_calculate_bust_probability_zero_when_no_cards(self, game):
        """Test bust probability is 0 when player has no number cards."""
        prob = game.calculate_bust_probability(game.players[0])
        assert prob == 0.0

    def test_calculate_bust_probability_mathematical(self):
        """Test bust probability calculation with exact mathematical values.

        Deck distribution: N copies of value N (except 0 has 1 copy)
        Total: 94 cards (79 number + 6 modifier + 9 action)
        """
        strategy = SimpleStrategy()
        players = [Player(name="Test", strategy=strategy)]
        logger = GameLogger(verbose=False)
        game = Game(players=players, logger=logger)

        player = game.players[0]

        # Draw a 5 from the deck (simulated by adding directly)
        five_card = NumberCard(5)
        player.add_number(five_card)
        game.deck.remove(five_card)

        # After drawing one 5:
        # - Deck has 93 cards remaining
        # - 4 fives left (originally 5, player has 1)
        # - Probability = 4/93
        prob_with_5 = game.calculate_bust_probability(player)
        expected_prob_5 = 4 / 93
        assert prob_with_5 == pytest.approx(expected_prob_5, rel=1e-9)

        # Now draw a 6 as well
        six_card = NumberCard(6)
        player.add_number(six_card)
        game.deck.remove(six_card)

        # After drawing one 5 and one 6:
        # - Deck has 92 cards remaining
        # - 4 fives left + 5 sixes left = 9 dangerous cards
        # - Probability = 9/92
        prob_with_5_and_6 = game.calculate_bust_probability(player)
        expected_prob_5_and_6 = 9 / 92
        assert prob_with_5_and_6 == pytest.approx(expected_prob_5_and_6, rel=1e-9)

    def test_play_round_advances_round_number(self, game):
        """Test play_round increments round number."""
        assert game.round_number == 0
        game.play_round()
        assert game.round_number == 1

    def test_play_round_rotates_dealer(self, game):
        """Test dealer rotates after each round."""
        assert game.dealer_index == 0
        game.play_round()
        assert game.dealer_index == 1
        game.play_round()
        assert game.dealer_index == 2
        game.play_round()
        assert game.dealer_index == 0  # Wraps around


class TestFlipThree:
    """Tests for Flip Three action card edge cases."""

    @pytest.fixture
    def game(self):
        """Create a test game with 3 players."""
        strategy = SimpleStrategy()
        players = [Player(name=f"Player_{i}", strategy=strategy) for i in range(3)]
        logger = GameLogger(verbose=False)
        return Game(players=players, logger=logger, winning_score=200)

    def test_flip_three_draws_modifier_card(self, game):
        """Test that Flip Three draws cards including modifier cards."""
        source = game.players[0]
        target = game.players[1]

        # Make target the highest scorer so strategy picks them
        target.total_score = 100

        # Give target a unique number card so they don't bust
        target.add_number(NumberCard(0))

        # Setup deck with controlled cards: 3 modifier cards
        game.deck.cards = [
            ModifierCard(ModifierType.PLUS_2),
            ModifierCard(ModifierType.PLUS_4),
            ModifierCard(ModifierType.PLUS_6),
        ]

        flip_three = ActionCard(ActionType.FLIP_THREE)
        game._resolve_action(flip_three, source)

        # Target should have received 3 modifier cards
        assert len(target.modifier_cards) == 3

    def test_flip_three_stops_on_bust(self, game):
        """Test that Flip Three stops drawing when target busts."""
        source = game.players[0]
        target = game.players[1]

        # Make target the highest scorer so strategy picks them
        target.total_score = 100

        # Give target a card that will cause bust on duplicate
        target.add_number(NumberCard(5))

        # Setup deck: duplicate 5 first (causes bust), then other cards
        game.deck.cards = [
            NumberCard(10),  # Won't be drawn (bust stops after first)
            NumberCard(9),  # Won't be drawn
            NumberCard(5),  # Causes bust (duplicate)
        ]

        flip_three = ActionCard(ActionType.FLIP_THREE)
        game._resolve_action(flip_three, source)

        # Target should have busted and be inactive
        assert not target.is_active
        assert target.get_round_score() == 0
        # Only the initial card (5) should be in number_cards
        assert len(target.number_cards) == 1

    def test_flip_three_stops_on_flip_7(self, game):
        """Test that Flip Three stops when target achieves Flip 7."""
        source = game.players[0]
        target = game.players[1]

        # Make target the highest scorer so strategy picks them
        target.total_score = 100

        # Give target 6 unique number cards (one away from Flip 7)
        for i in range(6):
            target.add_number(NumberCard(i))

        # Setup deck: first card completes Flip 7, others won't be drawn
        game.deck.cards = [
            NumberCard(10),  # Won't be drawn (Flip 7 achieved)
            NumberCard(9),  # Won't be drawn
            NumberCard(6),  # Completes Flip 7
        ]

        flip_three = ActionCard(ActionType.FLIP_THREE)
        game._resolve_action(flip_three, source)

        # Target should have exactly 7 cards (Flip 7 achieved)
        assert len(target.number_cards) == 7
        assert target.has_flip_7()
        assert game._flip_7_achieved

    def test_flip_three_resolves_nested_action(self, game):
        """Test that action cards drawn during Flip Three are resolved."""
        source = game.players[0]
        target = game.players[1]
        third_player = game.players[2]

        # Make target the highest scorer so strategy picks them for Flip Three
        target.total_score = 100
        # Make third_player next highest so they get frozen by the nested Freeze
        third_player.total_score = 50

        # Give target a number card so they don't bust
        target.add_number(NumberCard(0))

        # Setup deck: Freeze card (targets third player), then number cards
        game.deck.cards = [
            NumberCard(8),
            NumberCard(7),
            ActionCard(
                ActionType.FREEZE
            ),  # Will freeze third_player (highest active after target)
        ]

        flip_three = ActionCard(ActionType.FLIP_THREE)
        game._resolve_action(flip_three, source)

        # Third player should have been frozen by the nested Freeze action
        assert not third_player.is_active

    def test_action_depth_limit_prevents_overflow(self, game):
        """Test that recursion depth limit prevents stack overflow."""
        source = game.players[0]
        # Make source the highest scorer so it targets itself
        source.total_score = 100

        # Setup deck with many Flip Three cards (more than MAX_ACTION_DEPTH)
        game.deck.cards = [
            ActionCard(ActionType.FLIP_THREE) for _ in range(MAX_ACTION_DEPTH + 5)
        ]

        # This should NOT raise RecursionError due to depth limit
        flip_three = ActionCard(ActionType.FLIP_THREE)
        game._resolve_action(flip_three, source)

        # Game should still be in valid state (no crash)
        assert game._action_depth == 0  # Depth reset after resolution
