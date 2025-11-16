# Agentic Trading Stack

A production-ready microservices-based algorithmic trading system with simulated market data, technical analysis, signal generation, risk management, and paper trading execution.

## Architecture

```
┌─────────────┐
│  Simulator  │ ──► market.raw
└─────────────┘
       │
       ▼
┌──────────────────┐
│ Market Data      │ ──► market.normalized
│ Ingestor         │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Technical Trend  │ ──► indicators
│ Analyzer         │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Signal           │ ──► signals
│ Generator        │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Risk             │ ──► pretrade.approvals
│ Manager          │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Execution        │ ──► orders
│ Agent            │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Paper            │ ──► fills
│ Broker           │
└──────────────────┘
       │
       ▼
┌──────────────────┐
│ Monitoring       │
│ Agent            │ (tracks P&L, positions)
└──────────────────┘

All events ──► audit.events
```

## Components

### Microservices
1. **Market Data Ingestor** - Normalizes raw market data from simulator
2. **Technical Trend Analyzer** - Computes indicators (MA20, MA50, RSI, volume spikes)
3. **Signal Generator** - Generates BUY/SELL signals using momentum strategy
4. **Risk Manager** - Pre-trade risk checks (position limits, notional limits)
5. **Execution Agent** - Sends approved orders to paper broker
6. **Paper Broker** - Simulates order fills with slippage
7. **Monitoring Agent** - Tracks positions, P&L, and exposes metrics

### Infrastructure
- **Kafka** - Message bus for all inter-service communication
- **Zookeeper** - Kafka coordination
- **Docker Compose** - Container orchestration

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+ (for local development/testing)
- Make

### Setup

1. **Clone and configure**
   ```bash
   cp .env.sample .env
   # Edit .env if needed (defaults work fine)
   ```

2. **Build and run**
   ```bash
   make build
   make up
   ```

3. **Wait for services** (30-60 seconds)
   ```bash
   ./scripts/wait_for_services.sh
   ```

4. **Run acceptance tests**
   ```bash
   ./acceptance_tests.sh
   ```

### Service Endpoints

Once running, access these UIs:

- **Market Data Ingestor**: http://localhost:8001/docs
- **Technical Trend Analyzer**: http://localhost:8002/docs
- **Signal Generator**: http://localhost:8003/docs
- **Risk Manager**: http://localhost:8004/docs
- **Execution Agent**: http://localhost:8005/docs
- **Paper Broker**: http://localhost:8006/docs
- **Monitoring Agent**: http://localhost:8007/docs
  - Metrics: http://localhost:8007/metrics

### Health Checks

```bash
# Check all services
for port in 8001 8002 8003 8004 8005 8006 8007; do
  curl -s http://localhost:$port/health | jq
done
```

## Development

### Running Unit Tests

```bash
make test
```

### Running Individual Services Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Run a service (example: monitoring_agent)
cd services/monitoring_agent
python app.py
```

### Linting

```bash
make lint
```

## Testing

### Unit Tests
Each service has unit tests in its `tests/` directory:
```bash
pytest services/technical_trend_analyzer/tests/ -v
```

### Integration Tests
The acceptance test runs the full pipeline:
```bash
./acceptance_tests.sh
```

This test:
1. Starts all services via docker-compose
2. Waits for Kafka and services to be ready
3. Runs the simulator for 2 minutes
4. Validates that signals, orders, and fills were created
5. Checks monitoring agent reports valid P&L

## Configuration

### Environment Variables
Edit `.env` to configure:

```bash
# Kafka
KAFKA_BOOTSTRAP_SERVERS=kafka:9092

# Risk limits
MAX_NOTIONAL=100000
MAX_SYMBOL_EXPOSURE=0.3

# Paper broker
SLIPPAGE_PCT=0.002

# Simulator
SYMBOLS=AAPL,TSLA,RELI
SIMULATION_SPEED=10
```

### Service Configuration
Each service can be configured via environment variables in `docker-compose.yml`.

## Kafka Topics

| Topic | Description | Producer | Consumer(s) |
|-------|-------------|----------|-------------|
| `market.raw` | Raw tick/candle data | Simulator | Market Data Ingestor |
| `market.normalized` | Normalized OHLCV | Market Data Ingestor | Technical Trend Analyzer |
| `indicators` | Technical indicators | Technical Trend Analyzer | Signal Generator |
| `signals` | Trading signals | Signal Generator | Risk Manager |
| `pretrade.approvals` | Risk decisions | Risk Manager | Execution Agent |
| `orders` | Orders to execute | Execution Agent | Paper Broker, Monitoring |
| `fills` | Execution fills | Paper Broker | Monitoring Agent |
| `audit.events` | Audit trail | All services | (Archive/compliance) |

## Message Schemas

All message schemas are defined in `schemas/` as JSON Schema files and validated at runtime.

## Makefile Commands

```bash
make build       # Build all Docker images
make up          # Start all services
make down        # Stop all services
make logs        # Tail logs from all services
make test        # Run unit tests
make lint        # Run code linters
make clean       # Remove containers and volumes
```

## Troubleshooting

### Services won't start
```bash
# Check Kafka is ready
docker-compose logs kafka

# Restart everything
make down
make up
```

### No signals being generated
```bash
# Check if market data is flowing
curl http://localhost:8001/debug/last_messages

# Check if indicators are being computed
curl http://localhost:8002/debug/last_messages

# Check signal generator
curl http://localhost:8003/debug/last_messages
```

### Check Kafka topics
```bash
# List topics
docker-compose exec kafka kafka-topics --list --bootstrap-server localhost:9092

# Consume from a topic
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic signals \
  --from-beginning \
  --max-messages 10
```

### Reset everything
```bash
make clean
docker volume prune -f
make build
make up
```

## Project Structure

```
trading-agent/
├── docker-compose.yml           # Container orchestration
├── Makefile                     # Common commands
├── README.md                    # This file
├── pyproject.toml              # Python dependencies
├── requirements.txt            # Alternative dependency file
├── .env.sample                 # Environment template
├── acceptance_tests.sh         # E2E test script
├── schemas/                    # JSON schemas
│   ├── market_normalized.json
│   ├── indicators.json
│   ├── signals.json
│   ├── pretrade_approvals.json
│   ├── orders.json
│   └── fills.json
├── scripts/
│   ├── simulator.py           # Market data simulator
│   └── wait_for_services.sh  # Service readiness checker
├── services/                  # Microservices
│   ├── market_data_ingestor/
│   ├── technical_trend_analyzer/
│   ├── signal_generator/
│   ├── risk_manager/
│   ├── execution_agent/
│   ├── paper_broker/
│   └── monitoring_agent/
└── .github/
    └── workflows/
        └── ci.yml            # GitHub Actions CI
```

## License

MIT

## Contributing

1. Write tests for new features
2. Run `make test` and `make lint`
3. Ensure `acceptance_tests.sh` passes
4. Submit PR

## Support

For issues, please check the troubleshooting section or open a GitHub issue.

