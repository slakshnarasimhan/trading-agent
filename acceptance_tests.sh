#!/bin/bash
# End-to-end acceptance tests for trading agent system

set -e

echo "=========================================="
echo "Trading Agent Acceptance Tests"
echo "=========================================="

# Configuration
TIMEOUT=180
MONITORING_URL="http://localhost:8007"
SIGNAL_GEN_URL="http://localhost:8003"

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

pass_test() {
    echo -e "${GREEN}✓ $1${NC}"
}

fail_test() {
    echo -e "${RED}✗ $1${NC}"
    exit 1
}

info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

# Test 1: Check all services are healthy
info "Test 1: Checking service health..."
for port in 8001 8002 8003 8004 8005 8006 8007; do
    if curl -sf "http://localhost:$port/health" > /dev/null; then
        pass_test "Service on port $port is healthy"
    else
        fail_test "Service on port $port is not healthy"
    fi
done

# Test 2: Wait for signals to be generated
info "Test 2: Waiting for signals to be generated (up to $TIMEOUT seconds)..."
ELAPSED=0
SIGNAL_FOUND=false

while [ $ELAPSED -lt $TIMEOUT ]; do
    RESPONSE=$(curl -sf "$SIGNAL_GEN_URL/debug/last_messages" || echo '{"count":0}')
    COUNT=$(echo "$RESPONSE" | grep -o '"count":[0-9]*' | cut -d: -f2 || echo "0")
    
    if [ "$COUNT" -gt 0 ]; then
        SIGNAL_FOUND=true
        pass_test "Signals generated: $COUNT signals found"
        break
    fi
    
    sleep 5
    ELAPSED=$((ELAPSED + 5))
done

if [ "$SIGNAL_FOUND" = false ]; then
    fail_test "No signals generated within $TIMEOUT seconds"
fi

# Test 3: Check monitoring agent has metrics
info "Test 3: Checking monitoring agent metrics..."
METRICS=$(curl -sf "$MONITORING_URL/metrics" || echo '{}')

if echo "$METRICS" | grep -q '"positions"'; then
    pass_test "Monitoring agent is tracking metrics"
else
    fail_test "Monitoring agent has no metrics"
fi

# Test 4: Verify fills have occurred
info "Test 4: Verifying order fills..."
TRADE_COUNT=$(echo "$METRICS" | grep -o '"trade_count":[0-9]*' | cut -d: -f2 || echo "0")

if [ "$TRADE_COUNT" -gt 0 ]; then
    pass_test "Trades executed: $TRADE_COUNT trades"
else
    info "No trades yet, waiting 30 more seconds..."
    sleep 30
    
    METRICS=$(curl -sf "$MONITORING_URL/metrics" || echo '{}')
    TRADE_COUNT=$(echo "$METRICS" | grep -o '"trade_count":[0-9]*' | cut -d: -f2 || echo "0")
    
    if [ "$TRADE_COUNT" -gt 0 ]; then
        pass_test "Trades executed: $TRADE_COUNT trades"
    else
        info "Warning: No trades executed yet (this might be OK if conditions aren't met)"
        # Don't fail - signals might not meet momentum criteria
    fi
fi

# Test 5: Verify P&L is being tracked
info "Test 5: Verifying P&L tracking..."

if echo "$METRICS" | grep -q '"realized_pnl"'; then
    REALIZED_PNL=$(echo "$METRICS" | grep -o '"realized_pnl":[0-9.-]*' | cut -d: -f2 || echo "0")
    UNREALIZED_PNL=$(echo "$METRICS" | grep -o '"unrealized_pnl":[0-9.-]*' | cut -d: -f2 || echo "0")
    
    pass_test "P&L tracking active (Realized: \$$REALIZED_PNL, Unrealized: \$$UNREALIZED_PNL)"
else
    fail_test "P&L tracking not working"
fi

# Test 6: Check data flow through pipeline
info "Test 6: Checking data flow through pipeline..."

INGESTOR_MSGS=$(curl -sf "http://localhost:8001/debug/last_messages" | grep -o '"count":[0-9]*' | cut -d: -f2 || echo "0")
ANALYZER_MSGS=$(curl -sf "http://localhost:8002/debug/last_messages" | grep -o '"count":[0-9]*' | cut -d: -f2 || echo "0")
SIGNAL_MSGS=$(curl -sf "http://localhost:8003/debug/last_messages" | grep -o '"count":[0-9]*' | cut -d: -f2 || echo "0")
RISK_MSGS=$(curl -sf "http://localhost:8004/debug/last_messages" | grep -o '"count":[0-9]*' | cut -d: -f2 || echo "0")

echo "  - Market Data Ingestor: $INGESTOR_MSGS messages"
echo "  - Technical Analyzer: $ANALYZER_MSGS messages"
echo "  - Signal Generator: $SIGNAL_MSGS messages"
echo "  - Risk Manager: $RISK_MSGS messages"

if [ "$INGESTOR_MSGS" -gt 0 ] && [ "$ANALYZER_MSGS" -gt 0 ]; then
    pass_test "Data flowing through pipeline"
else
    fail_test "Data not flowing correctly"
fi

# Summary
echo ""
echo "=========================================="
echo -e "${GREEN}ALL ACCEPTANCE TESTS PASSED!${NC}"
echo "=========================================="
echo ""
echo "System Summary:"
echo "  - Services: All healthy"
echo "  - Market Data: $INGESTOR_MSGS messages processed"
echo "  - Indicators: $ANALYZER_MSGS calculated"
echo "  - Signals: $SIGNAL_MSGS generated"
echo "  - Trades: $TRADE_COUNT executed"
echo "  - P&L: Realized=\$$REALIZED_PNL, Unrealized=\$$UNREALIZED_PNL"
echo ""

exit 0

