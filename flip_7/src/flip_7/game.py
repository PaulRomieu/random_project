"""Game orchestrator for Flip 7."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .cards import Card, NumberCard, ModifierCard, ActionCard, ActionType
from .deck import Deck, DeckExhaustedException
from .player import Player

if TYPE_CHECKING:
    from .logger import GameLogger

# Re-export for backwards compatibility
__all__ = ["Game", "Deck", "Player"]

# Maximum recursion depth for action card resolution (prevents Flip Three chains from overflowing)
MAX_ACTION_DEPTH = 10


class Game:
    """Main game orchestrator for Flip 7."""

    def __init__(
        self,
        players: list[Player],
        logger: "GameLogger",
        winning_score: int = 200,
    ):
        self.players = players
        self.deck = Deck()
        self.logger = logger
        self.winning_score = winning_score
        self.dealer_index = 0
        self.round_number = 0
        self._flip_7_achieved = False
        self._action_depth = 0  # Tracks recursion depth for action card resolution

    def play(self) -> Player:
        """
        Play the game until someone wins.

        Returns:
            The winning player
        """
        while True:
            self.play_round()

            winner = self._check_winner()
            if winner:
                final_scores = {p.name: p.total_score for p in self.players}
                self.logger.game_end(winner.name, final_scores)
                return winner

    def play_round(self) -> None:
        """Execute one complete round."""
        self.round_number += 1
        self._flip_7_achieved = False

        for player in self.players:
            player.reset_for_round()

        dealer = self.players[self.dealer_index]
        self.logger.round_start(self.round_number, dealer.name)

        self._deal_initial_cards()

        # Play phase: loop until no active players or Flip 7
        while self.get_active_players() and not self._flip_7_achieved:
            made_action = False
            for player in self.players:
                if not player.is_active or self._flip_7_achieved:
                    continue
                self._player_turn(player)
                made_action = True

            if not made_action:
                break

        # Scoring phase
        round_scores = {p.name: p.get_round_score() for p in self.players}
        for player in self.players:
            player.total_score += round_scores[player.name]

        totals = {p.name: p.total_score for p in self.players}
        self.logger.round_end(round_scores, totals)

        # Cleanup: discard all cards
        for player in self.players:
            self.deck.discard_many(player.get_all_cards())

        self.dealer_index = (self.dealer_index + 1) % len(self.players)

    def _deal_initial_cards(self) -> None:
        """Deal one card to each player, starting from dealer."""
        num_players = len(self.players)
        for i in range(num_players):
            player_index = (self.dealer_index + i) % num_players
            player = self.players[player_index]

            self._ensure_deck_not_empty()
            card = self.deck.draw()
            self._process_card(card, player, is_deal=True)

    def _player_turn(self, player: Player) -> None:
        """Handle a single player's turn."""
        if not player.is_active:
            return

        should_hit = player.strategy.decide_hit_or_stay(player, self)

        if not should_hit:
            player.stay()
            reason = player.strategy.get_stay_reason(player, self)
            self.logger.stay(player.name, player.get_round_score(), reason)
            return

        self._ensure_deck_not_empty()
        card = self.deck.draw()
        self.logger.hit(player.name, card)
        self._process_card(card, player, is_deal=False)

    def _process_card(self, card: Card, player: Player, is_deal: bool) -> None:
        """Process a drawn card for a player."""
        if is_deal:
            self.logger.deal(player.name, card)

        if isinstance(card, NumberCard):
            self._handle_number_card(card, player)
        elif isinstance(card, ModifierCard):
            player.add_modifier(card)
        elif isinstance(card, ActionCard):
            self._resolve_action(card, player)

    def _handle_number_card(self, card: NumberCard, player: Player) -> None:
        """Handle a number card being received."""
        if player.has_number(card.value):
            if player.second_chance:
                self.logger.second_chance_used(player.name, card)
                self.deck.discard(card)
                self.deck.discard(player.second_chance)
                player.second_chance = None
            else:
                player.bust()
                self.logger.bust(player.name, card)
                self.deck.discard(card)
            return

        player.add_number(card)
        if player.has_flip_7():
            self._flip_7_achieved = True
            self.logger.flip_7(player.name)

    def _resolve_action(self, card: ActionCard, source: Player) -> None:
        """Resolve an action card."""
        # Guard against deep recursion (e.g., Flip Three drawing Flip Three)
        if self._action_depth >= MAX_ACTION_DEPTH:
            self.deck.discard(card)
            return

        self._action_depth += 1
        try:
            if card.action == ActionType.FREEZE:
                self._resolve_freeze(card, source)
            elif card.action == ActionType.FLIP_THREE:
                self._resolve_flip_three(card, source)
            elif card.action == ActionType.SECOND_CHANCE:
                self._resolve_second_chance(card, source)
        finally:
            self._action_depth -= 1

    def _resolve_freeze(self, card: ActionCard, source: Player) -> None:
        """Resolve a Freeze card."""
        candidates = [p for p in self.get_active_players() if p != source]

        if not candidates:
            target = source  # Must freeze self if alone
        else:
            target = source.strategy.choose_action_target(card, source, candidates)

        self.logger.action(source.name, target.name, card)
        target.freeze()
        self.logger.stay(target.name, target.get_round_score())
        self.deck.discard(card)

    def _resolve_flip_three(self, card: ActionCard, source: Player) -> None:
        """Resolve a Flip Three card - target draws 3 cards, resolving each immediately."""
        candidates = self.get_active_players()
        if not candidates:
            self.deck.discard(card)
            return

        target = source.strategy.choose_action_target(card, source, candidates)
        self.logger.action(source.name, target.name, card)
        self.deck.discard(card)

        # Target draws and resolves 3 cards one at a time (like 3 consecutive turns)
        for _ in range(3):
            if not target.is_active or self._flip_7_achieved:
                break

            self._ensure_deck_not_empty()
            drawn = self.deck.draw()
            self.logger.hit(target.name, drawn)

            if isinstance(drawn, NumberCard):
                self._handle_number_card(drawn, target)
            elif isinstance(drawn, ModifierCard):
                target.add_modifier(drawn)
            elif isinstance(drawn, ActionCard):
                # Resolve action cards immediately (including Freeze, Flip Three)
                self._resolve_action(drawn, target)

    def _resolve_second_chance(self, card: ActionCard, source: Player) -> None:
        """Resolve a Second Chance card."""
        if source.second_chance is None:
            source.second_chance = card
        else:
            others = [
                p
                for p in self.get_active_players()
                if p != source and p.second_chance is None
            ]
            if others:
                target = source.strategy.choose_action_target(card, source, others)
                self.logger.action(source.name, target.name, card)
                target.second_chance = card
            else:
                self.deck.discard(card)

    def get_active_players(self) -> list[Player]:
        """Get list of players who are still active in the round."""
        return [p for p in self.players if p.is_active]

    def get_leading_player(self, exclude: Player | None = None) -> Player | None:
        """Get the active player with the highest current score."""
        candidates = [p for p in self.get_active_players() if p != exclude]
        if not candidates:
            return None
        return max(candidates, key=lambda p: p.calculate_score())

    def cards_on_table(self) -> list[Card]:
        """Get all visible cards on the table (all players' cards)."""
        cards: list[Card] = []
        for player in self.players:
            cards.extend(player.get_all_cards())
        return cards

    def calculate_bust_probability(self, player: Player) -> float:
        """
        Calculate the probability of busting on the next draw.

        Returns:
            Float between 0.0 and 1.0
        """
        number_values = player.get_number_values()
        if not number_values:
            return 0.0

        total_remaining = len(self.deck)
        if total_remaining == 0:
            return 0.0

        # Use deck's optimized tracking to count dangerous cards
        dangerous = self.deck.get_bust_card_count(number_values)
        return dangerous / total_remaining

    def _check_winner(self) -> Player | None:
        """Check if any player has won."""
        winners = [p for p in self.players if p.total_score >= self.winning_score]
        if not winners:
            return None
        return max(winners, key=lambda p: p.total_score)

    def _ensure_deck_not_empty(self) -> None:
        """Ensure deck has cards, reshuffling if necessary.

        Raises:
            DeckExhaustedException: If both draw pile and discard pile are empty.
        """
        if self.deck.is_empty():
            self.deck.reshuffle()
            if self.deck.is_empty():
                raise DeckExhaustedException(
                    "Cannot draw: both draw pile and discard pile are empty"
                )
