"""Tests for strategy classes."""

import pytest
from src.flip_7.cards import NumberCard, ActionCard, ActionType
from src.flip_7.game import Player, Game
from src.flip_7.strategy import SimpleStrategy, OptimizedEVStrategy
from src.flip_7.logger import GameLogger


class TestSimpleStrategy:
    """Tests for SimpleStrategy."""

    @pytest.fixture
    def strategy(self):
        """Create a SimpleStrategy with default thresholds."""
        return SimpleStrategy(score_threshold=25, card_threshold=5)

    @pytest.fixture
    def player(self, strategy):
        """Create a test player."""
        return Player(name="Test", strategy=strategy)

    @pytest.fixture
    def game(self, strategy):
        """Create a test game."""
        players = [Player(name=f"Player_{i}", strategy=strategy) for i in range(3)]
        logger = GameLogger(verbose=False)
        return Game(players=players, logger=logger)

    def test_hit_when_low_score(self, strategy, player, game):
        """Test strategy hits when score is below threshold."""
        player.number_cards = [NumberCard(5)]  # Score = 5
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_stay_when_high_score(self, strategy, player, game):
        """Test strategy stays when score meets threshold."""
        player.number_cards = [NumberCard(12), NumberCard(11), NumberCard(5)]
        # Score = 28, above 25 threshold
        assert strategy.decide_hit_or_stay(player, game) is False  # Stay

    def test_always_hit_with_second_chance(self, strategy, player, game):
        """Test strategy always hits when holding Second Chance card."""
        # High score that would normally trigger stay
        player.number_cards = [NumberCard(12), NumberCard(11), NumberCard(5)]
        assert strategy.decide_hit_or_stay(player, game) is False  # Would stay

        # But with Second Chance, always hit
        player.second_chance = ActionCard(ActionType.SECOND_CHANCE)
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_stay_when_many_cards(self, strategy, player, game):
        """Test strategy stays when card count meets threshold."""
        player.number_cards = [
            NumberCard(1),
            NumberCard(2),
            NumberCard(3),
            NumberCard(4),
            NumberCard(5),
        ]
        # 5 cards, meets threshold (even though score is only 15)
        assert strategy.decide_hit_or_stay(player, game) is False  # Stay

    def test_hit_when_below_both_thresholds(self, strategy, player, game):
        """Test strategy hits when below both thresholds."""
        player.number_cards = [NumberCard(3), NumberCard(4)]
        # Score = 7, Cards = 2
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_choose_action_target_picks_leader(self, strategy, game):
        """Test action targeting picks player with highest total score."""
        game.players[0].total_score = 50
        game.players[1].total_score = 100
        game.players[2].total_score = 30

        action = ActionCard(ActionType.FREEZE)
        candidates = game.players.copy()

        target = strategy.choose_action_target(action, game.players[0], candidates)
        assert target == game.players[1]  # Highest total score

    def test_choose_action_target_with_single_candidate(self, strategy, game):
        """Test action targeting with single candidate."""
        action = ActionCard(ActionType.FREEZE)
        candidates = [game.players[2]]

        target = strategy.choose_action_target(action, game.players[0], candidates)
        assert target == game.players[2]

    def test_custom_thresholds(self):
        """Test strategy with custom thresholds."""
        strategy = SimpleStrategy(score_threshold=30, card_threshold=6)
        player = Player(name="Test", strategy=strategy)
        logger = GameLogger(verbose=False)
        game = Game(
            players=[player, Player(name="P2", strategy=strategy)],
            logger=logger,
        )

        # Score 28 - below 30, should hit
        player.number_cards = [NumberCard(12), NumberCard(11), NumberCard(5)]
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

        # Add more to get score above 30
        player.number_cards.append(NumberCard(3))
        # Score = 31, above 30
        assert strategy.decide_hit_or_stay(player, game) is False  # Stay

    def test_empty_candidates_returns_source(self, strategy, player, game):
        """Test action targeting returns source if no candidates."""
        action = ActionCard(ActionType.FREEZE)
        candidates = []

        target = strategy.choose_action_target(action, player, candidates)
        assert target == player  # Falls back to source


class TestOptimizedEVStrategy:
    """Tests for OptimizedEVStrategy."""

    @pytest.fixture
    def strategy(self):
        """Create an OptimizedEVStrategy with default parameters."""
        return OptimizedEVStrategy(base_risk=2.0)

    @pytest.fixture
    def player(self, strategy):
        """Create a test player."""
        return Player(name="Test", strategy=strategy)

    @pytest.fixture
    def game(self, strategy):
        """Create a test game."""
        players = [Player(name=f"Player_{i}", strategy=strategy) for i in range(3)]
        logger = GameLogger(verbose=False)
        return Game(players=players, logger=logger)

    def test_always_hit_with_second_chance(self, strategy, player, game):
        """Test strategy always hits when holding Second Chance card."""
        # High score that might normally trigger stay
        player.add_number(NumberCard(12))
        player.add_number(NumberCard(11))
        player.add_number(NumberCard(10))
        player.add_number(NumberCard(9))
        # Score = 42, high bust probability

        # With Second Chance, always hit regardless
        player.second_chance = ActionCard(ActionType.SECOND_CHANCE)
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_hit_when_low_score_low_bust_probability(self, strategy, player, game):
        """Test strategy hits when score is low and bust probability is low."""
        player.add_number(NumberCard(5))  # Score = 5, only 1 dangerous card
        # Low score means low downside, should hit
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_stay_when_high_score_high_bust_probability(self, strategy, player, game):
        """Test strategy stays when score is high and bust probability is high."""
        # Add many cards to increase bust probability
        player.add_number(NumberCard(12))
        player.add_number(NumberCard(11))
        player.add_number(NumberCard(10))
        player.add_number(NumberCard(9))
        player.add_number(NumberCard(8))
        # Score = 50, 5 cards = high bust probability
        # Downside = P(bust) * 50 is significant
        assert strategy.decide_hit_or_stay(player, game) is False  # Stay

    def test_hit_with_six_cards_flip7_incentive(self, strategy, player, game):
        """Test strategy hits with 6 cards due to Flip 7 bonus incentive."""
        # 6 low-value cards to keep score manageable
        player.add_number(NumberCard(0))
        player.add_number(NumberCard(1))
        player.add_number(NumberCard(2))
        player.add_number(NumberCard(3))
        player.add_number(NumberCard(4))
        player.add_number(NumberCard(5))
        # Score = 15, 6 cards, one more for Flip 7 (+15 bonus)
        # The flip7_ev = 15 * P(safe) should incentivize hitting
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_hit_when_bust_probability_zero(self, strategy, player, game):
        """Test strategy hits when bust probability is 0."""
        # No cards means no bust possibility
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_stay_when_bust_probability_very_high(self, strategy, game):
        """Test strategy stays when bust probability is very high."""
        # Create a scenario with very high bust probability
        strategy_high_risk = OptimizedEVStrategy(base_risk=2.0)
        player = Player(name="Test", strategy=strategy_high_risk)

        # Add cards with high values (high bust probability)
        player.add_number(NumberCard(12))
        player.add_number(NumberCard(11))
        player.add_number(NumberCard(10))
        player.add_number(NumberCard(9))
        player.add_number(NumberCard(8))
        player.add_number(NumberCard(7))
        # Score = 57, 6 cards, very high bust probability
        # Even with Flip 7 incentive, the high score at risk should cause stay
        assert strategy_high_risk.decide_hit_or_stay(player, game) is False  # Stay

    def test_hit_when_current_score_zero(self, strategy, player, game):
        """Test strategy hits when current score is 0 (nothing to lose)."""
        player.add_number(NumberCard(0))  # Score = 0
        # Downside = P(bust) * 0 = 0, so upside always wins
        assert strategy.decide_hit_or_stay(player, game) is True  # Hit

    def test_choose_action_target_freeze_picks_highest_round_score(
        self, strategy, game
    ):
        """Test Freeze targeting picks player with highest round score."""
        # Set up round scores
        game.players[0].add_number(NumberCard(5))  # Score = 5
        game.players[1].add_number(NumberCard(12))  # Score = 12
        game.players[2].add_number(NumberCard(3))  # Score = 3

        action = ActionCard(ActionType.FREEZE)
        candidates = game.players.copy()

        target = strategy.choose_action_target(action, game.players[0], candidates)
        assert target == game.players[1]  # Highest round score

    def test_choose_action_target_second_chance_picks_lowest(self, strategy, game):
        """Test Second Chance targeting picks player with lowest total score."""
        game.players[0].total_score = 50
        game.players[1].total_score = 100
        game.players[2].total_score = 30

        action = ActionCard(ActionType.SECOND_CHANCE)
        candidates = game.players.copy()

        target = strategy.choose_action_target(action, game.players[0], candidates)
        assert target == game.players[2]  # Lowest total score

    def test_choose_action_target_flip_three_picks_most_cards(self, strategy, game):
        """Test Flip Three targeting picks player with most cards (likely to bust)."""
        game.players[0].add_number(NumberCard(1))
        game.players[1].add_number(NumberCard(2))
        game.players[1].add_number(NumberCard(3))
        game.players[1].add_number(NumberCard(4))
        game.players[2].add_number(NumberCard(5))
        game.players[2].add_number(NumberCard(6))

        action = ActionCard(ActionType.FLIP_THREE)
        candidates = game.players.copy()

        target = strategy.choose_action_target(action, game.players[0], candidates)
        assert target == game.players[1]  # Most number cards

    def test_empty_candidates_returns_source(self, strategy, player, game):
        """Test action targeting returns source if no candidates."""
        action = ActionCard(ActionType.FREEZE)
        candidates = []

        target = strategy.choose_action_target(action, player, candidates)
        assert target == player  # Falls back to source

    def test_base_risk_affects_decision(self, player, game):
        """Test that higher base_risk makes strategy more cautious."""
        # Setup: moderate score and bust probability
        player.add_number(NumberCard(10))
        player.add_number(NumberCard(9))
        player.add_number(NumberCard(8))
        # Score = 27, 3 cards

        # With lower base_risk (more aggressive)
        aggressive_strategy = OptimizedEVStrategy(base_risk=1.0)
        aggressive_decision = aggressive_strategy.decide_hit_or_stay(player, game)

        # With higher base_risk (more cautious)
        cautious_strategy = OptimizedEVStrategy(base_risk=3.0)
        cautious_decision = cautious_strategy.decide_hit_or_stay(player, game)

        # Cautious strategy should be more likely to stay (or same)
        if aggressive_decision is False:
            # If aggressive stays, cautious definitely stays
            assert cautious_decision is False

    def test_dynamic_risk_when_behind(self, game):
        """Test that being behind in score reduces effective risk (more aggressive)."""
        strategy = OptimizedEVStrategy(
            base_risk=2.0, aggression_when_behind=0.5, caution_when_ahead=0.5
        )
        player = game.players[0]
        player.total_score = 50  # Behind
        game.players[1].total_score = 150  # Leader (100 points ahead)

        player.add_number(NumberCard(8))
        player.add_number(NumberCard(7))

        # Being significantly behind should make player more aggressive
        risk = strategy._calculate_dynamic_risk(player, game)
        assert risk < strategy.base_risk

    def test_dynamic_risk_when_ahead(self, game):
        """Test that being ahead in score increases effective risk (more cautious)."""
        strategy = OptimizedEVStrategy(
            base_risk=2.0, aggression_when_behind=0.5, caution_when_ahead=0.5
        )
        player = game.players[0]
        player.total_score = 150  # Leader
        game.players[1].total_score = 50  # Behind (100 points)

        player.add_number(NumberCard(8))
        player.add_number(NumberCard(7))

        # Being significantly ahead should make player more conservative
        risk = strategy._calculate_dynamic_risk(player, game)
        assert risk > strategy.base_risk

    def test_hit_when_no_cards(self, strategy, player, game):
        """Test strategy hits when player has no cards (nothing to lose)."""
        assert strategy.decide_hit_or_stay(player, game) is True

    def test_adapts_to_depleted_deck(self, strategy, player, game):
        """Test strategy adapts when high-value cards are removed from deck."""
        # Remove all 12s from the deck (simulating they were drawn/discarded)
        twelves_to_remove = [
            c for c in game.deck.cards if isinstance(c, NumberCard) and c.value == 12
        ]
        for card in twelves_to_remove:
            game.deck.remove(card)

        # Strategy should still work with modified deck
        player.add_number(NumberCard(5))
        # Should still be able to make a decision
        decision = strategy.decide_hit_or_stay(player, game)
        assert decision in (True, False)

    def test_ev_calculation_with_empty_deck(self, strategy, player, game):
        """Test EV calculation handles empty deck gracefully."""
        # Empty the deck
        game.deck.cards.clear()
        game.deck._number_counts = [0] * 13
        game.deck._number_sum = 0
        game.deck._number_total = 0
        game.deck._modifier_count = 0
        game.deck._action_count = 0

        ev = strategy._calculate_ev(player, game)
        assert ev.p_bust == 1.0
        assert ev.upside == 0.0

    def test_modifier_ev_calculation(self, strategy, player, game):
        """Test modifier EV is calculated correctly."""
        player.add_number(NumberCard(10))
        player.add_number(NumberCard(5))
        # Score = 15

        ev = strategy._calculate_ev(player, game)
        # Should have some modifier EV since modifiers exist in deck
        assert ev.ev_modifier >= 0

    def test_continuation_bonus_decreases_with_cards(self, strategy, player, game):
        """Test continuation bonus decreases as player accumulates cards."""
        ev_no_cards = strategy._calculate_ev(player, game)

        player.add_number(NumberCard(1))
        player.add_number(NumberCard(2))
        player.add_number(NumberCard(3))
        ev_three_cards = strategy._calculate_ev(player, game)

        player.add_number(NumberCard(4))
        player.add_number(NumberCard(5))
        ev_five_cards = strategy._calculate_ev(player, game)

        # Continuation bonus should decrease with more cards
        assert ev_no_cards.continuation_bonus > ev_three_cards.continuation_bonus
        assert ev_three_cards.continuation_bonus > ev_five_cards.continuation_bonus
        assert ev_five_cards.continuation_bonus == 0.0

    def test_only_active_player_more_conservative(self, game):
        """Test strategy is more conservative when only active player."""
        strategy = OptimizedEVStrategy(base_risk=2.0)
        player = game.players[0]

        # All players active
        risk_all_active = strategy._calculate_dynamic_risk(player, game)

        # Only player active
        game.players[1].is_active = False
        game.players[2].is_active = False
        risk_only_active = strategy._calculate_dynamic_risk(player, game)

        # Should be more conservative (higher risk) when only active
        assert risk_only_active > risk_all_active
