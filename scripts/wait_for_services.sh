#!/bin/bash
# Wait for all services to be healthy before proceeding

set -e

echo "Waiting for services to be ready..."

SERVICES=(
    "http://localhost:8001/health"
    "http://localhost:8002/health"
    "http://localhost:8003/health"
    "http://localhost:8004/health"
    "http://localhost:8005/health"
    "http://localhost:8006/health"
    "http://localhost:8007/health"
)

MAX_WAIT=120
ELAPSED=0

all_healthy() {
    for url in "${SERVICES[@]}"; do
        if ! curl -sf "$url" > /dev/null 2>&1; then
            return 1
        fi
    done
    return 0
}

while [ $ELAPSED -lt $MAX_WAIT ]; do
    if all_healthy; then
        echo "✓ All services are healthy!"
        exit 0
    fi
    
    echo "Waiting... ($ELAPSED/$MAX_WAIT seconds)"
    sleep 5
    ELAPSED=$((ELAPSED + 5))
done

echo "✗ Services did not become healthy within $MAX_WAIT seconds"
exit 1

