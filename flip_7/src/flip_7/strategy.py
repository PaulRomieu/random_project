"""Strategy classes for Flip 7 AI decision making."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING

from .cards import ActionType

if TYPE_CHECKING:
    from .cards import ActionCard
    from .game import Player, Game


@dataclass
class EVCalculation:
    """Holds expected value calculation results to avoid duplicate computation."""

    p_bust: float
    p_safe: float
    upside: float
    downside: float
    avg_card_value: float
    flip7_ev: float
    current_score: int
    risk_tolerance: float = 1.0


class Strategy(ABC):
    """Abstract base class for player decision-making strategies."""

    @abstractmethod
    def decide_hit_or_stay(self, player: "Player", game: "Game") -> bool:
        """
        Decide whether the player should hit (draw another card) or stay.

        Args:
            player: The player making the decision
            game: The current game state

        Returns:
            True to Hit (draw a card), False to Stay (bank points)
        """
        pass

    def get_stay_reason(self, player: "Player", game: "Game") -> str:
        """
        Get a human-readable explanation for why the player is staying.
        Called only when decide_hit_or_stay returns False.

        Args:
            player: The player making the decision
            game: The current game state

        Returns:
            A string explaining why the player is staying
        """
        return "Strategy decision to stay"

    def choose_action_target(
        self,
        action: "ActionCard",
        source: "Player",
        candidates: list["Player"],
    ) -> "Player":
        """
        Choose a target for an action card.

        Default implementation:
        - Second Chance: target the player with the lowest total score (beneficial)
        - Other actions: target the player with the highest total score (harmful)

        Args:
            action: The action card being played
            source: The player who drew the action card
            candidates: List of valid target players (pre-filtered)

        Returns:
            The player to target with the action
        """
        if not candidates:
            return source  # Fallback: target self if no candidates

        if action.action == ActionType.SECOND_CHANCE:
            # Second Chance is beneficial, give to lower-ranked player
            return min(candidates, key=lambda p: p.total_score)

        # Other actions (Freeze, Flip Three) are harmful, target game leader
        return max(candidates, key=lambda p: p.total_score)

    def _has_second_chance(self, player: "Player") -> bool:
        """Check if player has a Second Chance safety net."""
        return player.second_chance

    @staticmethod
    def _calculate_flip7_ev(p_safe: float, cards_to_flip7: int) -> float:
        """
        Calculate Flip 7 expected value.

        Args:
            p_safe: Probability of drawing a safe card
            cards_to_flip7: Number of cards needed to reach 7

        Returns:
            Expected value contribution from Flip 7 bonus
        """
        if cards_to_flip7 > 0 and p_safe > 0:
            return 15 * (p_safe**cards_to_flip7)
        return 0.0


class SimpleStrategy(Strategy):
    """
    A simple threshold-based strategy.

    Decision logic:
    - Stay if score >= score_threshold (default 25)
    - Stay if holding >= card_threshold number cards (default 5)
    - Hit otherwise

    Action targeting:
    - Uses default targeting (lowest score for beneficial, highest for harmful)
    """

    def __init__(self, score_threshold: int = 25, card_threshold: int = 5):
        self.score_threshold = score_threshold
        self.card_threshold = card_threshold

    def _should_stay(self, player: "Player") -> tuple[bool, list[str]]:
        """
        Check if thresholds are met for staying.

        Returns:
            Tuple of (should_stay, list of reasons)
        """
        score = player.calculate_score()
        num_cards = len(player.number_cards)
        reasons = []

        if score >= self.score_threshold:
            reasons.append(f"score {score} >= threshold {self.score_threshold}")
        if num_cards >= self.card_threshold:
            reasons.append(f"cards {num_cards} >= threshold {self.card_threshold}")

        return bool(reasons), reasons

    def decide_hit_or_stay(self, player: "Player", game: "Game") -> bool:
        """Hit unless score or card thresholds are met."""
        if self._has_second_chance(player):
            return True

        should_stay, _ = self._should_stay(player)
        return not should_stay

    def get_stay_reason(self, player: "Player", game: "Game") -> str:
        """Explain why SimpleStrategy is staying."""
        _, reasons = self._should_stay(player)
        if reasons:
            return f"SimpleStrategy: {' and '.join(reasons)}"
        return "SimpleStrategy: unknown reason"


class EVStrategy(Strategy):
    """
    Expected Value strategy using bust probability and Flip 7 potential.

    Decision logic:
    - Always hit if holding a Second Chance card
    - Otherwise, compare expected upside vs downside:
      - Upside = P(safe) × expected_gain
      - Downside = P(bust) × current_score × risk_tolerance
    - Hit if upside > downside

    Expected gain includes:
    - avg_card_value: estimated value of a successful draw
    - flip7_ev: expected value of Flip 7 bonus = 15 × P(safe)^(cards_to_flip7)

    Parameters:
        avg_card_value: Expected value of a successful draw (default 8.0)
                        Note: actual deck average is ~8.23 (650/79 number cards)
        risk_tolerance: Multiplier on downside risk (default 1.0)
                        >1 = more cautious, <1 = more aggressive
    """

    def __init__(self, avg_card_value: float = 8.0, risk_tolerance: float = 1.0):
        self.avg_card_value = avg_card_value
        self.risk_tolerance = risk_tolerance

    def _calculate_ev(self, player: "Player", game: "Game") -> EVCalculation:
        """Calculate expected value components for the current game state."""
        current_score = player.calculate_score()
        p_bust = game.calculate_bust_probability(player)
        p_safe = 1.0 - p_bust
        cards_to_flip7 = 7 - len(player.number_cards)
        flip7_ev = self._calculate_flip7_ev(p_safe, cards_to_flip7)

        upside = p_safe * self.avg_card_value + flip7_ev
        downside = p_bust * current_score * self.risk_tolerance

        return EVCalculation(
            p_bust=p_bust,
            p_safe=p_safe,
            upside=upside,
            downside=downside,
            avg_card_value=self.avg_card_value,
            flip7_ev=flip7_ev,
            current_score=current_score,
            risk_tolerance=self.risk_tolerance,
        )

    def decide_hit_or_stay(self, player: "Player", game: "Game") -> bool:
        """Hit if expected value of hitting exceeds staying."""
        if self._has_second_chance(player):
            return True

        ev = self._calculate_ev(player, game)
        return ev.upside > ev.downside

    def get_stay_reason(self, player: "Player", game: "Game") -> str:
        """Explain why EVStrategy is staying."""
        ev = self._calculate_ev(player, game)
        return (
            f"EVStrategy: upside {ev.upside:.2f} <= downside {ev.downside:.2f} "
            f"(p_bust={ev.p_bust:.3f}, p_safe={ev.p_safe:.3f}, "
            f"avg_card={ev.avg_card_value:.1f}, flip7_ev={ev.flip7_ev:.2f}, "
            f"risk_tolerance={ev.risk_tolerance:.1f}, score={ev.current_score})"
        )


@dataclass
class OptimizedEVCalculation:
    """Holds detailed EV calculation results for OptimizedEVStrategy."""

    p_bust: float
    p_safe_number: float
    p_modifier: float
    ev_safe_number: float
    ev_modifier: float
    ev_card: float
    flip7_ev: float
    continuation_bonus: float
    upside: float
    downside: float
    risk: float
    current_score: int


class OptimizedEVStrategy(Strategy):
    """
    Optimized Expected Value strategy with accurate card-type probabilities
    and game-state aware risk adjustment.

    Key improvements over OptimizedEVStrategy:
    1. Separates probability by card type (numbers, modifiers, actions)
    2. Properly values modifier cards (+2 to +10, x2)
    3. Accurate Flip 7 calculation (only NUMBER cards progress toward bonus)
    4. Dynamic risk adjustment based on game position
    5. Round awareness (considers active opponents)

    Parameters:
        base_risk: Base risk tolerance multiplier (default 2.0)
                   Higher = more conservative, which wins in multiplayer
        aggression_when_behind: Risk reduction when behind in score (default 0)
        caution_when_ahead: Risk increase when ahead in score (default 0)
    """

    def __init__(
        self,
        base_risk: float = 2.0,
        aggression_when_behind: float = 0,
        caution_when_ahead: float = 0,
    ):
        self.base_risk = base_risk
        self.aggression_when_behind = aggression_when_behind
        self.caution_when_ahead = caution_when_ahead

    def _calculate_dynamic_risk(self, player: "Player", game: "Game") -> float:
        """
        Calculate dynamic risk tolerance based on game state.

        - Behind in total score → more aggressive (lower risk multiplier)
        - Ahead in total score → more conservative (higher risk multiplier)
        - Only active player → can be more conservative
        """
        risk = self.base_risk

        # Calculate position relative to leader
        max_opponent_score = max(
            (p.total_score for p in game.players if p != player), default=0
        )
        score_diff = player.total_score - max_opponent_score

        # Adjust risk based on position
        if score_diff < -50:  # Significantly behind
            risk -= self.aggression_when_behind
        elif score_diff < -20:  # Somewhat behind
            risk -= self.aggression_when_behind * 0.5
        elif score_diff > 50:  # Significantly ahead
            risk += self.caution_when_ahead
        elif score_diff > 20:  # Somewhat ahead
            risk += self.caution_when_ahead * 0.5

        # If only active player, can afford to be slightly more conservative
        active_players = game.get_active_players()
        if len(active_players) == 1 and active_players[0] == player:
            risk += 0.3

        return max(0.3, risk)  # Don't go below 0.3 (too aggressive)

    def _calculate_modifier_ev(
        self, player: "Player", dist: dict, p_modifier: float
    ) -> float:
        """Calculate expected value from modifier cards."""
        if dist["modifiers"] == 0:
            return 0.0

        additive_count = dist["modifiers"] - (1 if dist["has_times_2"] else 0)
        avg_additive = (
            dist["modifier_sum"] / additive_count if additive_count > 0 else 0
        )
        number_sum = sum(c.value for c in player.number_cards)
        x2_value = number_sum

        if dist["has_times_2"] and additive_count > 0:
            p_x2 = 1 / dist["modifiers"]
            p_additive = additive_count / dist["modifiers"]
            avg_modifier = p_x2 * x2_value + p_additive * avg_additive
        elif dist["has_times_2"]:
            avg_modifier = x2_value
        else:
            avg_modifier = avg_additive

        return p_modifier * avg_modifier

    def _calculate_ev(self, player: "Player", game: "Game") -> OptimizedEVCalculation:
        """Calculate detailed EV components for the current game state."""
        current_score = player.calculate_score()
        player_values = player.get_number_values()
        dist = game.deck.get_card_distribution(player_values)
        total = dist["total"]

        if total == 0:
            return OptimizedEVCalculation(
                p_bust=1.0,
                p_safe_number=0.0,
                p_modifier=0.0,
                ev_safe_number=0.0,
                ev_modifier=0.0,
                ev_card=0.0,
                flip7_ev=0.0,
                continuation_bonus=0.0,
                upside=0.0,
                downside=0.0,
                risk=self.base_risk,
                current_score=current_score,
            )

        # Calculate probabilities for each card type
        p_bust = dist["bust_numbers"] / total
        p_safe_number = dist["safe_numbers"] / total
        p_modifier = dist["modifiers"] / total

        # Expected value for safe numbers
        avg_safe_number = (
            dist["safe_number_sum"] / dist["safe_numbers"]
            if dist["safe_numbers"] > 0
            else 0
        )
        ev_safe_number = p_safe_number * avg_safe_number

        # Expected value for modifiers
        ev_modifier = self._calculate_modifier_ev(player, dist, p_modifier)

        # Actions valued at 0 (conservative estimate)
        ev_card = ev_safe_number + ev_modifier

        # Flip 7 expected value (only NUMBER cards count)
        cards_to_flip7 = 7 - len(player.number_cards)
        flip7_ev = self._calculate_flip7_ev(p_safe_number, cards_to_flip7)

        # Continuation bonus for early rounds
        num_cards = len(player.number_cards)
        continuation_bonus = max(0, (5 - num_cards)) * 1.5

        upside = ev_card + flip7_ev + continuation_bonus
        risk = self._calculate_dynamic_risk(player, game)
        downside = p_bust * current_score * risk

        return OptimizedEVCalculation(
            p_bust=p_bust,
            p_safe_number=p_safe_number,
            p_modifier=p_modifier,
            ev_safe_number=ev_safe_number,
            ev_modifier=ev_modifier,
            ev_card=ev_card,
            flip7_ev=flip7_ev,
            continuation_bonus=continuation_bonus,
            upside=upside,
            downside=downside,
            risk=risk,
            current_score=current_score,
        )

    def decide_hit_or_stay(self, player: "Player", game: "Game") -> bool:
        """
        Hit if expected value of hitting exceeds staying.
        Uses accurate card-type probabilities and game-aware risk.
        """
        if self._has_second_chance(player):
            return True

        ev = self._calculate_ev(player, game)
        return ev.upside > ev.downside

    def get_stay_reason(self, player: "Player", game: "Game") -> str:
        """Explain why OptimizedEVStrategy is staying."""
        ev = self._calculate_ev(player, game)

        if ev.p_bust == 1.0 and ev.p_safe_number == 0.0:
            return "OptimizedEVStrategy: no cards remaining in deck"

        return (
            f"OptimizedEVStrategy: upside {ev.upside:.2f} <= downside {ev.downside:.2f} "
            f"(p_bust={ev.p_bust:.3f}, ev_card={ev.ev_card:.2f} [safe={ev.ev_safe_number:.2f}, "
            f"mod={ev.ev_modifier:.2f}], flip7_ev={ev.flip7_ev:.2f}, "
            f"continuation={ev.continuation_bonus:.2f}, risk={ev.risk:.2f}, score={ev.current_score})"
        )

    def choose_action_target(
        self,
        action: "ActionCard",
        source: "Player",
        candidates: list["Player"],
    ) -> "Player":
        """
        Choose target based on action type, considering both round and game state.

        - Second Chance: give to player who needs it most (lowest total, most cards)
        - Freeze: freeze the player with highest round score (threatens us most)
        - Flip Three: target player with highest bust probability
        """
        if not candidates:
            return source

        if action.action == ActionType.SECOND_CHANCE:
            # Give to lowest total score player (beneficial)
            return min(candidates, key=lambda p: p.total_score)

        if action.action == ActionType.FREEZE:
            # Freeze the player with highest current ROUND score
            return max(candidates, key=lambda p: p.calculate_score())

        # Flip Three: target player most likely to bust (most number cards)
        return max(candidates, key=lambda p: len(p.number_cards))
