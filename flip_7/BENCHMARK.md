# Running Strategy Comparisons

## Quick Start

```bash
uv run python run_config.py configs/3_players_basic.json
```

## JSON Config Format

Create a `.json` file with:

```json
{
  "games": 1000,
  "players": [
    {"name": "Alice", "strategy": "Simple"},
    {"name": "Bob", "strategy": "DynamicEV"},
    {"name": "Charlie", "strategy": "DynamicEV", "params": {"risk_tolerance": 0.5}}
  ]
}
```

### Fields

| Field | Required | Description |
|-------|----------|-------------|
| `games` | No | Number of games to run (default: 100) |
| `winning_score` | No | Score to win (default: 200) |
| `seed` | No | Random seed for reproducibility |
| `players` | Yes | List of player configs |

### Player Config

| Field | Required | Description |
|-------|----------|-------------|
| `name` | Yes | Player name (shown in results) |
| `strategy` | No | Strategy name (default: "Simple") |
| `params` | No | Strategy parameters |

## Available Strategies

| Strategy | Params | Description |
|----------|--------|-------------|
| `Simple` | `score_threshold` (25), `card_threshold` (5) | Stay when thresholds reached |
| `EV` | `avg_card_value` (8.0), `risk_tolerance` (1.0) | Expected value calculation |
| `DynamicEV` | `risk_tolerance` (1.0) | EV with deck tracking |

### risk_tolerance

- `< 1.0` = Aggressive (takes more risks)
- `= 1.0` = Neutral
- `> 1.0` = Conservative (plays safe)

## Example Configs

### Compare risk tolerance levels

```json
{
  "games": 1000,
  "players": [
    {"name": "Aggressive", "strategy": "DynamicEV", "params": {"risk_tolerance": 0.5}},
    {"name": "Neutral", "strategy": "DynamicEV", "params": {"risk_tolerance": 1.0}},
    {"name": "Conservative", "strategy": "DynamicEV", "params": {"risk_tolerance": 2.0}}
  ]
}
```

### 5 players mixed

```json
{
  "games": 1000,
  "players": [
    {"name": "Simple_1", "strategy": "Simple"},
    {"name": "Simple_2", "strategy": "Simple"},
    {"name": "EV_player", "strategy": "EV"},
    {"name": "DynamicEV_1", "strategy": "DynamicEV"},
    {"name": "DynamicEV_2", "strategy": "DynamicEV"}
  ]
}
```

## Running Multiple Configs

```bash
# Run each config
for config in configs/*.json; do
  echo "=== $config ==="
  uv run python run_config.py "$config"
  echo
done
```
