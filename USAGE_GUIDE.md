# Trading Agent Usage Guide

## How to Interact with the System

The trading system is **autonomous and event-driven**. Once started, it automatically:
1. Generates market data for your symbols
2. Analyzes technical indicators
3. Generates trading signals
4. Performs risk checks
5. Executes trades via paper broker
6. Tracks P&L and positions

## 1. Configure Stock Symbols

### Edit `.env` file:

```bash
# Open in your editor
nano .env   # or vim .env, or code .env

# Configure symbols (comma-separated)
SYMBOLS=AAPL,TSLA,GOOGL,MSFT,NVDA

# Then restart services
docker-compose down
docker-compose up -d
```

### Available Configuration Options:

```bash
# Stock Symbols to Trade
SYMBOLS=AAPL,TSLA,RELI,GOOGL,MSFT

# Risk Management
MAX_NOTIONAL=100000              # Max $ per trade
MAX_SYMBOL_EXPOSURE=0.3          # Max 30% of capital per symbol
MAX_DAILY_LOSS=5000              # Alert threshold

# Simulator Speed
SIMULATION_SPEED=10              # 10x real-time (1 minute = 6 seconds)
SIMULATION_DURATION_MINUTES=10   # How long to run

# Broker Settings
SLIPPAGE_PCT=0.002               # 0.2% slippage on fills
INITIAL_CAPITAL=1000000          # $1M starting capital
```

## 2. Monitor the System (REST APIs)

### View Real-Time Metrics

```bash
# Current positions and P&L
curl http://localhost:8007/metrics | jq

# Example output:
{
  "positions": {
    "AAPL": {"quantity": 50, "avg_cost": 150.25},
    "TSLA": {"quantity": -20, "avg_cost": 201.50}
  },
  "unrealized_pnl": 1234.56,
  "realized_pnl": 567.89,
  "total_pnl": 1802.45,
  "open_orders": [],
  "trade_count": 5
}
```

### View Generated Signals

```bash
# Last signals generated
curl http://localhost:8003/debug/last_messages | jq

# Example output:
{
  "count": 3,
  "messages": [
    {
      "indicators": {
        "symbol": "AAPL",
        "ma_20": 152.5,
        "ma_50": 150.0,
        "rsi": 62.3,
        "volume_spike": 2.1
      },
      "signal": {
        "signal_id": "abc-123",
        "symbol": "AAPL",
        "side": "BUY",
        "size_hint": 150.0,
        "confidence": 0.75,
        "timestamp": "2024-01-01T12:00:00Z"
      }
    }
  ]
}
```

### View Risk Decisions

```bash
# See what risk manager approved/rejected
curl http://localhost:8004/debug/last_messages | jq
```

### View Executed Trades

```bash
# Check paper broker fills
curl http://localhost:8006/debug/last_messages | jq
```

## 3. Interactive API Exploration

### Open Swagger UI for Any Service:

- **Monitoring/Metrics**: http://localhost:8007/docs
- **Signal Generator**: http://localhost:8003/docs
- **Risk Manager**: http://localhost:8004/docs
- **Paper Broker**: http://localhost:8006/docs
- **All Services**: http://localhost:800[1-7]/docs

You can **test API endpoints directly** from the browser using the interactive docs.

## 4. Advanced Interactions

### Manually Send an Order to Paper Broker

```bash
curl -X POST http://localhost:8006/orders \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "manual-001",
    "signal_id": "test-signal",
    "symbol": "AAPL",
    "side": "BUY",
    "size": 10,
    "type": "MARKET",
    "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
  }'
```

### Check Order Status

```bash
curl http://localhost:8006/orders/manual-001 | jq
```

### View Current Risk Positions

```bash
curl http://localhost:8004/positions | jq
```

## 5. Customize Trading Strategy

### Edit Signal Generation Logic:

```bash
# Open the signal generator logic
nano services/signal_generator/logic.py

# Modify the strategy rules (lines ~50-70):
# - Change MA crossover periods
# - Adjust RSI thresholds
# - Modify volume spike requirements
# - Change confidence scoring

# Restart the service
docker-compose restart signal_generator
```

### Example Custom Strategy:

```python
# In services/signal_generator/logic.py

# Current: BUY when ma_20 > ma_50 and rsi < 70 and volume_spike > 1.5

# Change to more aggressive:
if ma_20 > ma_50 and rsi < 75 and volume_spike > 1.2:
    side = "BUY"

# Or add your own indicators:
if ma_20 > ma_50 and rsi < 70 and volume_spike > 2.0 and close > ma_50 * 1.02:
    side = "BUY"
```

## 6. Real-Time Monitoring

### Watch Logs Live

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f signal_generator
docker-compose logs -f monitoring_agent

# Filter for important events
docker-compose logs -f | grep -i "signal\|trade\|fill"
```

### Monitor Kafka Topics

```bash
# Watch signals being generated
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic signals \
  --from-beginning

# Watch fills happening
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic fills \
  --from-beginning
```

## 7. Typical Workflows

### Add a New Symbol Mid-Run

```bash
# 1. Edit .env and add symbol
echo "SYMBOLS=AAPL,TSLA,RELI,NVDA" >> .env

# 2. Restart simulator
docker-compose restart simulator
```

### Change Risk Limits

```bash
# Edit .env
nano .env

# Change:
MAX_NOTIONAL=50000
MAX_SYMBOL_EXPOSURE=0.2

# Restart risk manager
docker-compose restart risk_manager
```

### Reset Everything

```bash
# Stop all services
docker-compose down

# Clear data (Kafka topics will be recreated)
docker volume prune -f

# Start fresh
docker-compose up -d
```

## 8. Understanding the Flow

```
1. YOU configure symbols in .env
   ↓
2. Simulator generates OHLCV data automatically
   ↓
3. Analyzer computes indicators (MA, RSI, etc.)
   ↓
4. Signal Generator creates BUY/SELL signals when conditions met
   ↓
5. Risk Manager checks limits and approves/rejects
   ↓
6. Execution Agent converts approvals to orders
   ↓
7. Paper Broker fills orders with simulated slippage
   ↓
8. Monitoring Agent tracks P&L
   ↓
9. YOU view results via metrics API or logs
```

## 9. Query Examples

### "Show me what AAPL is doing"

```bash
# Check if we have a position
curl -s http://localhost:8007/metrics | jq '.positions.AAPL'

# Check recent signals for AAPL
curl -s http://localhost:8003/debug/last_messages | \
  jq '.messages[] | select(.signal.symbol == "AAPL")'
```

### "How much money have I made?"

```bash
curl -s http://localhost:8007/metrics | jq '{
  realized_pnl: .realized_pnl,
  unrealized_pnl: .unrealized_pnl,
  total_pnl: .total_pnl,
  trades: .trade_count
}'
```

### "Why was my signal rejected?"

```bash
curl -s http://localhost:8004/debug/last_messages | \
  jq '.messages[] | select(.approval.approved == false) | .approval.reasons'
```

## 10. Pro Tips

1. **Start Simple**: Use default 3 symbols first (AAPL, TSLA, RELI)
2. **Wait for Data**: Need 50+ candles (~5 minutes at 10x speed) for indicators
3. **Monitor Metrics**: http://localhost:8007/metrics is your dashboard
4. **Check Logs**: `docker-compose logs -f` shows everything happening
5. **Experiment**: Change strategy logic and restart just that service
6. **Paper Trading**: Everything is simulated - experiment freely!

## Need Help?

```bash
# Check service health
for port in {8001..8007}; do 
  echo -n "Port $port: "
  curl -sf http://localhost:$port/health | jq -r .status
done

# View all Kafka topics
docker-compose exec kafka kafka-topics --list --bootstrap-server localhost:9092

# Check what's running
docker-compose ps
```

Happy Trading! 📈

