# Flip 7 - AI Card Game Simulation

A Python simulation of the **Flip 7** press-your-luck card game with AI strategies.

## Game Overview

Players draw cards to score points. First to **200 points** wins. Each turn:
- **Hit**: Draw a card and add it to your hand
- **Stay**: Bank your current points and exit the round

**Bust Rule**: Drawing a duplicate number = **0 points** for the round.  
**Flip 7 Bonus**: 7 unique number cards = **+15 points** and instant round end.

### Card Distribution (94 cards)
| Type | Cards |
|------|-------|
| Numbers | 1×0, 1×1, 2×2, 3×3, ... 12×12 |
| Modifiers | +2, +4, +6, +8, +10, ×2 |
| Actions | 3× Freeze, 3× Flip Three, 3× Second Chance |

---

## Installation

```bash
cd flip_7
uv sync   # or: pip install -e .
```

Requires **Python 3.12+**

---

## Quick Start

### Simple Game (CLI)

```bash
python main.py                    # Default: 3 players, SimpleStrategy
python main.py --players 5        # 5 players (3-15)
python main.py --winning-score 300
python main.py --seed 42          # Reproducible results
python main.py -p 4 -w 150 -s 123 # Combined
```

### Config-Based Games

For strategy comparisons, use JSON configs:

```bash
python run_config.py configs/best_ones.json
```

**Output:**
```
Running 10000 games...

=== Results ===
  Optimized Conservative (2.0): 1523 wins (15.2%)
  Simple_31: 1289 wins (12.9%)
  ...
```

---

## Configuration Files

Create JSON configs in `configs/` for custom matchups.

### Config Structure

```json
{
  "games": 1000,
  "winning_score": 200,
  "verbose": false,
  "seed": 42,
  "players": [
    {"name": "Alice", "strategy": "Simple"},
    {"name": "Bob", "strategy": "OptimizedEV", "params": {"base_risk": 2.0}}
  ]
}
```

| Field | Default | Description |
|-------|---------|-------------|
| `games` | 100 | Number of games to simulate |
| `winning_score` | 200 | Target score to win |
| `verbose` | false | Show play-by-play logs |
| `seed` | null | Random seed |
| `players` | required | List of player configs |

---

## Strategies

### 1. SimpleStrategy
Threshold-based. Stay when score or card count reaches threshold.

```json
{"name": "Player", "strategy": "Simple", "params": {"score_threshold": 30, "card_threshold": 5}}
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `score_threshold` | 25 | Stay when score ≥ value |
| `card_threshold` | 5 | Stay when cards ≥ count |

### 2. OptimizedEVStrategy
Advanced Expected Value strategy with game-state awareness and position-based risk adjustment.

```json
{
  "name": "Player",
  "strategy": "OptimizedEV",
  "params": {"base_risk": 2.0, "aggression_when_behind": 0.3, "caution_when_ahead": 0.3}
}
```

| Parameter | Default | Description |
|-----------|---------|-------------|
| `base_risk` | 2.0 | Base risk tolerance (>1 = cautious, <1 = aggressive) |
| `aggression_when_behind` | 0.3 | Risk reduction when losing |
| `caution_when_ahead` | 0.3 | Risk increase when winning |

---

## Benchmarking

Run systematic strategy comparisons:

```bash
python benchmark.py <command> [options]
```

### Commands

**Compare Two Strategies:**
```bash
python benchmark.py compare \
  --strategy1 Simple \
  --strategy2 "OptimizedEV:base_risk=2.0" \
  --player-range 2:10 \
  --games 1000
```

**Grid Search (Parameter Optimization):**
```bash
python benchmark.py grid-search \
  --strategy OptimizedEV \
  --param base_risk \
  --range 1.0:3.0:0.25 \
  --opponent Simple \
  --games 500
```

**Tournament (All Strategies):**
```bash
python benchmark.py tournament --games 5000 --output results.csv
```

**Scaling Test:**
```bash
python benchmark.py scaling --strategy OptimizedEV --player-range 3:15
```

### Common Options
| Flag | Description |
|------|-------------|
| `-g, --games` | Games per scenario (default: 1000) |
| `-w, --winning-score` | Target score (default: 200) |
| `-s, --seed` | Random seed |
| `-v, --verbose` | Show game logs |
| `-o, --output` | Export results to CSV |

### Strategy Spec Format
```bash
"Simple"                              # Default params
"OptimizedEV:base_risk=2.5"           # Single param
"Simple:score_threshold=30"           # With threshold
```

---

## Project Structure

```
flip_7/
├── main.py           # Quick single-game CLI
├── run_config.py     # JSON config runner
├── benchmark.py      # Benchmarking CLI
├── configs/          # Example configurations
└── src/flip_7/
    ├── cards.py      # Card types (Number, Modifier, Action)
    ├── deck.py       # Deck with probability tracking
    ├── player.py     # Player state and scoring
    ├── game.py       # Game orchestrator
    ├── strategy.py   # AI strategies
    ├── logger.py     # Game event logging
    └── benchmark.py  # Benchmark framework
```

---

## Example Configs

### Strategy Comparison
```json
{
  "games": 5000,
  "players": [
    {"name": "Simple_28", "strategy": "Simple", "params": {"score_threshold": 28}},
    {"name": "Optimized", "strategy": "OptimizedEV", "params": {"base_risk": 2.0}},
    {"name": "Aggressive", "strategy": "OptimizedEV", "params": {"base_risk": 1.5}}
  ]
}
```

### Risk Level Sweep
```json
{
  "games": 10000,
  "players": [
    {"name": "Aggressive", "strategy": "OptimizedEV", "params": {"base_risk": 1.0}},
    {"name": "Balanced", "strategy": "OptimizedEV", "params": {"base_risk": 2.0}},
    {"name": "Cautious", "strategy": "OptimizedEV", "params": {"base_risk": 3.0}}
  ]
}
```

---

## Decision Logic

### OptimizedEV Calculation
Compares expected upside vs downside:
- **Upside** = P(safe) × expected_card_value + flip7_ev + continuation_bonus
- **Downside** = P(bust) × current_score × dynamic_risk

Hit if **upside > downside**. Always hit when holding Second Chance (free bust protection).

Dynamic risk adjusts based on game position:
- Behind → more aggressive (lower risk)
- Ahead → more conservative (higher risk)

### Action Targeting
| Action | Target |
|--------|--------|
| Freeze | Highest round score |
| Flip Three | Most cards (likely to bust) |
| Second Chance | Lowest total score (beneficial) |

---

## Tests

```bash
pytest tests/
```
