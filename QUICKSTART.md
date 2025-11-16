# Quick Start Guide

## Get Started in 5 Minutes

### 1. Initial Setup (30 seconds)

```bash
cd /home/narasimhan/workarea/trading-agent
cp .env.sample .env
```

### 2. Build Everything (2-3 minutes)

```bash
make build
```

### 3. Start All Services (30 seconds)

```bash
make up
```

### 4. Wait for Services to Be Ready (30-60 seconds)

```bash
./scripts/wait_for_services.sh
```

### 5. Run Acceptance Tests (1-2 minutes)

```bash
./acceptance_tests.sh
```

## What You Should See

### Expected Output

```
==========================================
Trading Agent Acceptance Tests
==========================================
ℹ Test 1: Checking service health...
✓ Service on port 8001 is healthy
✓ Service on port 8002 is healthy
✓ Service on port 8003 is healthy
✓ Service on port 8004 is healthy
✓ Service on port 8005 is healthy
✓ Service on port 8006 is healthy
✓ Service on port 8007 is healthy
ℹ Test 2: Waiting for signals to be generated...
✓ Signals generated: 5 signals found
ℹ Test 3: Checking monitoring agent metrics...
✓ Monitoring agent is tracking metrics
ℹ Test 4: Verifying order fills...
✓ Trades executed: 3 trades
ℹ Test 5: Verifying P&L tracking...
✓ P&L tracking active (Realized: $123.45, Unrealized: $67.89)
ℹ Test 6: Checking data flow through pipeline...
✓ Data flowing through pipeline

==========================================
ALL ACCEPTANCE TESTS PASSED!
==========================================
```

## Explore the System

### View Service UIs

Open these URLs in your browser:

- **Market Data Ingestor**: http://localhost:8001/docs
- **Technical Analyzer**: http://localhost:8002/docs
- **Signal Generator**: http://localhost:8003/docs
- **Risk Manager**: http://localhost:8004/docs
- **Execution Agent**: http://localhost:8005/docs
- **Paper Broker**: http://localhost:8006/docs
- **Monitoring Agent**: http://localhost:8007/docs

### Check Metrics

```bash
# View current positions and P&L
curl http://localhost:8007/metrics | jq

# View last processed signals
curl http://localhost:8003/debug/last_messages | jq

# View risk decisions
curl http://localhost:8004/debug/last_messages | jq
```

### Monitor Logs

```bash
# View all service logs
make logs

# View specific service logs
docker-compose logs -f signal_generator
docker-compose logs -f monitoring_agent
```

### Inspect Kafka Topics

```bash
# List all topics
docker-compose exec kafka kafka-topics --list --bootstrap-server localhost:9092

# Consume from signals topic
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic signals \
  --from-beginning \
  --max-messages 5
```

## Common Commands

```bash
# Stop everything
make down

# Restart a specific service
docker-compose restart signal_generator

# View service status
docker-compose ps

# Clean everything and start fresh
make clean
make build
make up
```

## Troubleshooting

### Services Won't Start

```bash
# Check what's running
docker-compose ps

# Check logs for errors
docker-compose logs kafka
docker-compose logs zookeeper

# Restart from scratch
make down
make clean
make build
make up
```

### No Signals Being Generated

The signal generation depends on market conditions meeting the momentum strategy criteria:
- `ma_20 > ma_50` and `rsi < 70` and `volume_spike > 1.5` for BUY
- `ma_20 < ma_50` and `rsi > 30` and `volume_spike > 1.5` for SELL

Wait 2-3 minutes for enough data to accumulate (need 50+ candles per symbol).

### Kafka Connection Issues

```bash
# Verify Kafka is healthy
docker-compose exec kafka kafka-broker-api-versions --bootstrap-server localhost:9092

# Restart Kafka
docker-compose restart zookeeper kafka
```

## Next Steps

1. **Modify the Strategy**: Edit `services/signal_generator/logic.py`
2. **Adjust Risk Limits**: Edit `.env` and restart services
3. **Add More Symbols**: Update `SYMBOLS` in `.env`
4. **Run Unit Tests**: `make test`
5. **View Architecture**: See `README.md` for detailed documentation

## System Requirements

- Docker & Docker Compose
- 4GB+ RAM
- 2+ CPU cores
- 10GB disk space

Enjoy your algorithmic trading system! 🚀

