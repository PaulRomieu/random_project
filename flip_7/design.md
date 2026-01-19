# Flip 7 - Implementation Design Document

## Overview

A **Flip 7** card game simulation supporting 3-15 players. Simple design, extensible later.

---

## 1. Project Structure (Simplified)

```
flip_7/
├── Rules.md              # Game rules reference
├── design.md             # This document
├── pyproject.toml        # uv configuration
├── src/
│   └── flip_7/
│       ├── __init__.py
│       ├── cards.py      # Card classes
│       ├── game.py       # Deck, Player, Game (all-in-one)
│       ├── strategy.py   # Strategy interface + SimpleStrategy
│       └── logger.py     # Play-by-play logging
├── tests/
│   ├── __init__.py
│   ├── test_cards.py
│   ├── test_game.py
│   └── test_strategy.py
└── main.py               # CLI entry point
```

---

## 2. Core Classes

### 2.1 Cards (`cards.py`)

**Enums:**
```python
class CardType(Enum):
    NUMBER = "number"
    MODIFIER = "modifier"
    ACTION = "action"

class ModifierType(Enum):
    PLUS_2 = 2
    PLUS_4 = 4
    PLUS_6 = 6
    PLUS_8 = 8
    PLUS_10 = 10
    TIMES_2 = "x2"

class ActionType(Enum):
    FREEZE = "freeze"
    FLIP_THREE = "flip_three"
    SECOND_CHANCE = "second_chance"
```

**Card Classes:**
```python
@dataclass
class NumberCard:
    value: int  # 0-12

@dataclass
class ModifierCard:
    modifier: ModifierType

@dataclass  
class ActionCard:
    action: ActionType

Card = NumberCard | ModifierCard | ActionCard
```

---

### 2.2 Game Components (`game.py`)

#### Deck
```python
class Deck:
    cards: list[Card]           # Draw pile
    discard_pile: list[Card]    # Discarded cards
    
    def __init__(self)          # Create full 94-card deck, shuffled
    def draw(self) -> Card      # Draw one card
    def discard(self, card: Card)
    def reshuffle(self)         # Shuffle discard into draw pile
    def is_empty(self) -> bool
```

**Deck Methods Explained:**

| Method | Purpose | When Called | Returns |
|--------|---------|-------------|---------|
| `__init__()` | Creates the full 94-card deck with correct distribution (see below), then shuffles it. `discard_pile` starts empty. | Once at game start | None |
| `draw()` | Removes and returns the top card from `cards`. **Does NOT auto-reshuffle** - caller must check `is_empty()` and call `reshuffle()` if needed. | Every time a card is needed | `Card` |
| `discard(card)` | Adds a card to `discard_pile`. Used at end of round when all player cards are collected. | End of each round (cleanup phase) | None |
| `reshuffle()` | Moves all cards from `discard_pile` back to `cards`, shuffles, empties `discard_pile`. Per rules: "shuffle all discarded cards to form a new deck". | When deck runs out mid-game | None |
| `is_empty()` | Checks if `cards` list is empty. Caller should reshuffle before next draw if true. | Before drawing, to check if reshuffle needed | `bool` |

**Card Distribution (94 total):**
- Numbers: 1×0, 1×1, 2×2, 3×3, ... 12×12
- Modifiers: 1 each of +2, +4, +6, +8, +10, x2
- Actions: 3× Freeze, 3× Flip Three, 3× Second Chance

**Important Rule:** Cards are NOT reshuffled back after each round. They stay in `discard_pile`. Only when the deck runs empty do we reshuffle. This is per the rules: "Set all cards from the round to the side. Do not shuffle them back into the deck."

#### Player
```python
class Player:
    name: str
    total_score: int = 0
    
    # Current round
    number_cards: list[NumberCard]
    modifier_cards: list[ModifierCard]
    second_chance: ActionCard | None
    
    # Status
    is_active: bool = True
    
    # AI
    strategy: Strategy
    
    def receive_number(self, card: NumberCard) -> bool  # Returns True if bust
    def receive_modifier(self, card: ModifierCard)
    def calculate_score(self) -> int
    def has_flip_7(self) -> bool
    def stay(self)
    def freeze(self)
    def bust(self)
    def reset_for_round(self)
```

**Player Methods Explained:**

| Method | Purpose | When Called | Returns |
|--------|---------|-------------|---------|
| `receive_number(card)` | Adds a number card to player's hand. Checks if this causes a **bust** (duplicate number already held). | Every time a player draws a NumberCard | `True` if bust, `False` otherwise |
| `receive_modifier(card)` | Adds a modifier card (+2, x2, etc.) to player's collection. No bust possible with modifiers. | When a player draws a ModifierCard | None |
| `calculate_score()` | Computes current round score using the formula below. Used for strategy decisions and final scoring. | Strategy decisions, round end, finding leading player | `int` score |
| `has_flip_7()` | Checks if player has **7 unique number cards** (0-12). This is the instant round-win condition. | After every number card is drawn | `True` if 7 unique numbers |
| `stay()` | Player voluntarily stops playing. Sets `is_active = False`. Current score is banked. | When strategy decides to Stay | None |
| `freeze()` | Player was hit by Freeze card from another player. Same effect as `stay()` but triggered externally. | When another player plays Freeze on them | None |
| `bust()` | Player drew a duplicate number. Sets `is_active = False`. Round score = 0 (nothing banked). | When `receive_number()` returns `True` | None |
| `reset_for_round()` | Clears all cards, resets `is_active = True`, clears `second_chance`. Prepares player for new round. | At the start of each round | None |

**Why separate `stay()`, `freeze()`, `bust()`?**
- They represent different game events with different logging needs
- `stay()` = voluntary, `freeze()` = forced by opponent, `bust()` = bad luck
- Makes debugging and logs clearer

**Score Calculation:**
```
1. sum = sum of all number card values
2. if x2 modifier: sum = sum * 2
3. add all +N modifiers
4. if has 7 unique numbers: add 15 bonus
```

#### Game
```python
class Game:
    players: list[Player]
    deck: Deck
    logger: GameLogger
    winning_score: int = 200
    dealer_index: int = 0
    round_number: int = 0
    
    def play(self) -> Player              # Returns winner
    def play_round(self)
    def deal_initial_cards(self)
    def player_turn(self, player: Player)
    def resolve_action(self, card: ActionCard, source: Player, target: Player)
    def get_leading_player(self, exclude: Player | None = None) -> Player | None
    def get_active_players(self) -> list[Player]
    def cards_on_table(self) -> list[Card]  # All visible cards
    def calculate_bust_probability(self, player: Player) -> float
```

**Game Methods Explained:**

| Method | Purpose | When Called | Returns |
|--------|---------|-------------|---------|
| `play()` | **Main entry point**. Runs rounds in a loop until someone reaches `winning_score` (200). | Once, to start a game | `Player` (the winner) |
| `play_round()` | Executes one complete round: deal → player turns → scoring → cleanup → rotate dealer. | Called by `play()` each round | None |
| `deal_initial_cards()` | Deals 1 card to each player starting from dealer. If an Action card is drawn during dealing, it's resolved immediately before continuing. | Start of each round | None |
| `player_turn(player)` | Handles one player's turn: asks strategy Hit/Stay, draws card if Hit, processes the result (bust/flip7/action). | For each active player during play phase | None |
| `resolve_action(card, source, target)` | Executes an action card's effect on the target. Handles Freeze (bank & deactivate), Flip Three (draw 3), Second Chance (save for later). | When any action card is drawn | None |
| `get_leading_player(exclude)` | Finds the **active** player with highest current round score. `exclude` param used for Freeze (can't freeze yourself unless alone). | When choosing action card targets | `Player` or `None` |
| `get_active_players()` | Returns list of players who haven't busted/stayed/frozen. Used to check if round should continue. | Multiple times per round | `list[Player]` |
| `cards_on_table()` | Collects ALL visible cards from ALL players (number + modifier cards). Needed for probability calculation. | When calculating bust probability | `list[Card]` |
| `calculate_bust_probability(player)` | Given current game state, calculates the probability that this player will bust on their next draw. Can be used by advanced strategies. | Optional - when strategy needs probability info | `float` (0.0 to 1.0) |

**Method Call Hierarchy:**
```
play()
 └── play_round() [loop until winner]
      ├── deal_initial_cards()
      │    └── resolve_action() [if action drawn during deal]
      │         └── get_leading_player(exclude=source)
      │
      └── player_turn() [loop for each active player]
           ├── get_active_players() [check if round continues]
           ├── calculate_bust_probability() [optional, for strategy]
           │    └── cards_on_table()
           └── resolve_action() [if action drawn]
                └── get_leading_player(exclude=source)
```

**Bust Probability Calculation (in Game):**
```python
def calculate_bust_probability(self, player: Player) -> float:
    # Cards that would cause bust = cards matching player's numbers
    player_numbers = {c.value for c in player.number_cards}
    
    # Cards visible = discard pile + all cards on table
    visible = self.deck.discard_pile + self.cards_on_table()
    
    # Count remaining dangerous cards
    total_remaining = len(self.deck.cards)
    dangerous = 0
    for num in player_numbers:
        # Original count - seen count
        original = num  # e.g., 12 has 12 copies, 5 has 5 copies
        seen = sum(1 for c in visible if isinstance(c, NumberCard) and c.value == num)
        seen += 1  # Player already has one
        dangerous += max(0, original - seen)
    
    return dangerous / total_remaining if total_remaining > 0 else 0
```

---

### 2.3 Strategy (`strategy.py`)

```python
class Strategy(ABC):
    @abstractmethod
    def decide_hit_or_stay(self, player: Player, game: Game) -> bool:
        """Returns True to Hit, False to Stay"""
        pass
    
    @abstractmethod
    def choose_action_target(
        self, 
        action: ActionCard, 
        source: Player, 
        candidates: list[Player]
    ) -> Player:
        """Choose target for action card (candidates excludes source for Freeze)"""
        pass
```

**Strategy Methods Explained:**

| Method | Purpose | Parameters | Returns |
|--------|---------|------------|---------|
| `decide_hit_or_stay(player, game)` | The core decision: should this player draw another card or stop? Has access to full game state for advanced strategies. | `player`: the player deciding, `game`: full game state (other players, deck size, etc.) | `True` = Hit (draw), `False` = Stay (stop) |
| `choose_action_target(action, source, candidates)` | When an action card is drawn, who should it target? `candidates` is pre-filtered (e.g., excludes `source` for Freeze). | `action`: the card drawn, `source`: who drew it, `candidates`: valid targets | `Player` to target |

**Why pass `game` to strategy?**
- Allows access to `game.calculate_bust_probability(player)` for smart decisions
- Can see other players' scores to make strategic choices
- Can check deck size (risk increases as deck shrinks)

**SimpleStrategy:**
```python
class SimpleStrategy(Strategy):
    score_threshold: int = 25
    card_threshold: int = 5
    
    def decide_hit_or_stay(self, player: Player, game: Game) -> bool:
        score = player.calculate_score()
        cards = len(player.number_cards)
        
        if score >= self.score_threshold:
            return False  # Stay
        if cards >= self.card_threshold:
            return False  # Stay
        return True  # Hit
    
    def choose_action_target(self, action, source, candidates) -> Player:
        # Target leading player (by current round score)
        return max(candidates, key=lambda p: p.calculate_score())
```

**SimpleStrategy Logic:**
- **Stay** if score ≥ 25 points (decent round)
- **Stay** if holding ≥ 5 number cards (high bust risk)
- **Hit** otherwise
- **Action targeting**: Always pick the player with highest current score (hurt the leader)

---

### 2.4 Logger (`logger.py`)

```python
@dataclass
class LogEntry:
    round: int
    event: str
    player: str | None
    details: str

class GameLogger:
    entries: list[LogEntry]
    verbose: bool = True
    
    def log(self, round: int, event: str, player: str | None, details: str)
    def round_start(self, round_num: int, dealer: str)
    def deal(self, player: str, card: Card)
    def hit(self, player: str, card: Card)
    def stay(self, player: str, score: int)
    def bust(self, player: str, card: Card)
    def flip_7(self, player: str)
    def action(self, source: str, target: str, action: ActionCard)
    def round_end(self, scores: dict[str, int])
    def game_end(self, winner: str, final_scores: dict[str, int])
    def print_summary(self)
```

**Logger Methods Explained:**

| Method | Purpose | When Called |
|--------|---------|-------------|
| `log(round, event, player, details)` | Internal method - creates a `LogEntry` and appends to `entries`. If `verbose=True`, also prints to console. | Called by all other methods |
| `round_start(round_num, dealer)` | Logs "Round X starts, Dealer: Y" | Beginning of `play_round()` |
| `deal(player, card)` | Logs "Player receives [card]" during initial deal phase | `deal_initial_cards()` |
| `hit(player, card)` | Logs "Player hits, draws [card]" | When player chooses Hit |
| `stay(player, score)` | Logs "Player stays with X points" | When player chooses Stay or is frozen |
| `bust(player, card)` | Logs "Player BUSTS on [card]!" | When `receive_number()` returns True |
| `flip_7(player)` | Logs "Player achieves FLIP 7!" | When `has_flip_7()` returns True |
| `action(source, target, action)` | Logs "Player plays [action] on Target" | When resolving action cards |
| `round_end(scores)` | Logs all player scores for the round | End of `play_round()` |
| `game_end(winner, final_scores)` | Logs winner and all final totals | When `play()` finishes |
| `print_summary()` | Outputs a formatted summary of all entries | End of game or on demand |

**Log Output Example:**
```
[Round 1] Dealer: Player_1
  DEAL: Player_1 receives NumberCard(7)
  DEAL: Player_2 receives NumberCard(12)
  DEAL: Player_3 receives ActionCard(FlipThree) -> targets Player_2
    Player_2 receives NumberCard(3)
    Player_2 receives NumberCard(9)
    Player_2 receives ModifierCard(+4)
  Player_1: HIT -> NumberCard(4)
  Player_1: HIT -> NumberCard(11)
  Player_1: STAY (score: 22)
  Player_2: HIT -> NumberCard(12) -> BUST!
  Player_3: HIT -> NumberCard(5)
  Player_3: STAY (score: 5)
[Round 1 End] Scores: Player_1=22, Player_2=0, Player_3=5
               Totals: Player_1=22, Player_2=0, Player_3=5
```

---

## 3. Game Flow

```
GAME START
├── Create deck (94 cards, shuffled)
├── Create players with strategies
└── dealer = 0

ROUND (repeat until winner)
├── Reset all players for round
├── DEAL: 1 card to each player
│   └── If Action: resolve immediately
├── PLAY LOOP (while active players AND no Flip 7)
│   └── For each active player:
│       ├── Strategy decides Hit/Stay
│       ├── Stay → bank score, mark inactive
│       └── Hit → draw card
│           ├── Number → check bust/Flip 7
│           ├── Modifier → add to player
│           └── Action → resolve
├── SCORE: add round scores to totals
├── CLEANUP: discard all cards, rotate dealer
└── Check if anyone >= 200

GAME END
└── Winner = highest score (among those >= 200)
```

---

## 4. Action Card Rules

### Freeze
- Target: Leading active player **excluding yourself**
- Effect: Target banks current score, becomes inactive
- If you're the only active player: you must freeze yourself

### Flip Three
- Target: Leading active player (can be yourself if alone)
- Effect: Target draws 3 cards, one at a time
- Stop early if: bust or Flip 7
- If Second Chance drawn: keep it for use
- If other Actions drawn: queue, resolve after all 3

### Second Chance
- Keep this card (only 1 allowed per player)
- When you would bust: discard Second Chance + duplicate, no bust
- If dealt another while holding one: give to another player or discard
- Discarded at end of round (even if unused)

---

## 5. CLI Usage

```bash
# Run simulation
uv run python main.py --players 5 --games 10

# Options
--players N       Number of players (3-15)
--games N         Number of games to simulate
--winning-score N Target score (default 200)
--verbose         Show detailed play-by-play
--seed N          Random seed for reproducibility
```

---

## 6. Configuration

```toml
# pyproject.toml
[project]
name = "flip-7"
version = "0.1.0"
requires-python = ">=3.12"

[tool.uv]
dev-dependencies = [
    "pytest>=8.0",
]
```

---

## 7. Implementation Order

1. ⬜ `cards.py` - Enums and card dataclasses
2. ⬜ `game.py` - Deck, Player, Game
3. ⬜ `strategy.py` - Strategy ABC + SimpleStrategy
4. ⬜ `logger.py` - GameLogger
5. ⬜ `main.py` - CLI entry point
6. ⬜ Tests
7. ⬜ Run and iterate

---