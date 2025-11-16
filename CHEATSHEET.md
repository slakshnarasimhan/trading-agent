# Trading Agent Cheat Sheet

## Quick Reference for Common Tasks

### 🎯 Change Stock Symbols

```bash
# 1. Edit .env file
nano .env

# 2. Change this line:
SYMBOLS=AAPL,TSLA,GOOGL,MSFT,AMZN

# 3. Restart services
docker-compose down && docker-compose up -d
```

### 📊 View Current Status

```bash
# Dashboard in one command
curl -s http://localhost:8007/metrics | jq '{
  positions: .positions,
  pnl: .total_pnl,
  trades: .trade_count
}'
```

### 🔍 Check What's Happening

```bash
# Signals being generated
curl http://localhost:8003/debug/last_messages | jq '.messages[].signal'

# Risk decisions
curl http://localhost:8004/debug/last_messages | jq '.messages[].approval'

# Recent fills
curl http://localhost:8006/debug/last_messages | jq '.messages[].fill'
```

### 🖥️ Open Web Interfaces

```
Monitoring Dashboard:  http://localhost:8007/docs
Signal Generator:      http://localhost:8003/docs
Risk Manager:          http://localhost:8004/docs
Paper Broker:          http://localhost:8006/docs
```

### 📝 Watch Live Activity

```bash
# All logs
docker-compose logs -f

# Just important events
docker-compose logs -f | grep -E "signal|fill|order|APPROVED|REJECTED"

# Specific service
docker-compose logs -f signal_generator
```

### ⚙️ Modify Strategy

```bash
# 1. Edit signal generation rules
nano services/signal_generator/logic.py

# 2. Find line ~50: "if ma_20 > ma_50 and rsi < 70..."
#    Change thresholds as needed

# 3. Restart just that service
docker-compose restart signal_generator
```

### 🎚️ Adjust Risk Limits

```bash
# Edit .env
nano .env

# Change these:
MAX_NOTIONAL=50000           # Max $ per trade
MAX_SYMBOL_EXPOSURE=0.25     # Max 25% per symbol
MAX_DAILY_LOSS=3000          # Loss alert threshold

# Restart risk manager
docker-compose restart risk_manager
```

### 🔄 Common Operations

```bash
# Start everything
make up

# Stop everything
make down

# Restart a service
docker-compose restart signal_generator

# View running containers
docker-compose ps

# Fresh start (deletes all data)
make clean && make build && make up
```

### 📈 Query Specific Symbol

```bash
# Check AAPL position
curl -s http://localhost:8007/metrics | jq '.positions.AAPL'

# Last AAPL signal
curl -s http://localhost:8003/debug/last_messages | \
  jq '.messages[] | select(.signal.symbol == "AAPL") | .signal' | head -20

# AAPL indicators
curl -s http://localhost:8002/debug/last_messages | \
  jq '.messages[] | select(.indicators.symbol == "AAPL") | .indicators' | head -20
```

### 🐛 Troubleshooting

```bash
# Check all services are healthy
for port in {8001..8007}; do
  curl -sf http://localhost:$port/health && echo " ✓ $port" || echo " ✗ $port"
done

# Check Kafka
docker-compose exec kafka kafka-topics --list --bootstrap-server localhost:9092

# View service status
docker-compose ps

# Restart problem service
docker-compose restart <service_name>
```

### 🎮 Manual Testing

```bash
# Send manual order to broker
curl -X POST http://localhost:8006/orders \
  -H "Content-Type: application/json" \
  -d '{
    "order_id": "test-'$(date +%s)'",
    "signal_id": "manual",
    "symbol": "AAPL",
    "side": "BUY",
    "size": 10,
    "type": "MARKET",
    "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"
  }'

# Check order filled
sleep 2
curl http://localhost:8007/metrics | jq .positions
```

### 📊 Performance Monitoring

```bash
# P&L Summary
curl -s http://localhost:8007/metrics | jq '{
  realized: .realized_pnl,
  unrealized: .unrealized_pnl,
  total: .total_pnl,
  trades: .trade_count
}'

# Win/Loss Analysis (check logs)
docker-compose logs monitoring_agent | grep -i pnl
```

### 🎯 Speed Control

```bash
# Edit .env
SIMULATION_SPEED=1    # Real-time (slow, good for debugging)
SIMULATION_SPEED=10   # 10x speed (default)
SIMULATION_SPEED=60   # 1 hour in 1 minute (fast testing)

# Restart simulator
docker-compose restart simulator
```

### 💾 Data Access

```bash
# Export all signals
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic signals \
  --from-beginning \
  --timeout-ms 5000 > signals.json

# Export all fills
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic fills \
  --from-beginning \
  --timeout-ms 5000 > fills.json
```

### 🧪 Testing

```bash
# Run unit tests
make test

# Run specific test file
pytest services/signal_generator/tests/test_logic.py -v

# Run acceptance tests
./acceptance_tests.sh
```

## Default Credentials / Config

```
Kafka:     kafka:9092
Zookeeper: zookeeper:2181
Symbols:   AAPL, TSLA, RELI
Capital:   $1,000,000
Speed:     10x real-time
Duration:  10 minutes (simulated)
```

## Port Reference

```
8001 - Market Data Ingestor
8002 - Technical Trend Analyzer  
8003 - Signal Generator
8004 - Risk Manager
8005 - Execution Agent
8006 - Paper Broker
8007 - Monitoring Agent
9092 - Kafka
2181 - Zookeeper
```

---

**💡 Pro Tip**: Keep `http://localhost:8007/metrics` open in browser and refresh to see live updates!


