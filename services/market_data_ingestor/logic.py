"""
Business logic for market data normalization and validation.
"""
import json
import os
from typing import Any, Dict

import jsonschema

# Load schemas
SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "../../schemas")


def load_schema(schema_name: str) -> dict:
    """Load a JSON schema from file."""
    schema_path = os.path.join(SCHEMA_DIR, f"{schema_name}.json")
    with open(schema_path, "r") as f:
        return json.load(f)


def normalize_market_data(raw_data: dict) -> dict:
    """
    Normalize raw market data to standardized format.

    Args:
        raw_data: Raw market data from simulator

    Returns:
        Normalized market data dictionary
    """
    # Extract and normalize fields
    normalized = {
        "symbol": raw_data["symbol"],
        "timestamp": raw_data["timestamp"],
        "open": float(raw_data["open"]),
        "high": float(raw_data["high"]),
        "low": float(raw_data["low"]),
        "close": float(raw_data["close"]),
        "volume": float(raw_data["volume"]),
        "source": raw_data.get("source", "unknown"),
    }

    return normalized


def validate_schema(data: Dict[str, Any], schema_name: str) -> bool:
    """
    Validate data against a JSON schema.

    Args:
        data: Data to validate
        schema_name: Name of schema file (without .json extension)

    Returns:
        True if valid, False otherwise
    """
    try:
        schema = load_schema(schema_name)
        jsonschema.validate(instance=data, schema=schema)
        return True
    except jsonschema.ValidationError as e:
        print(f"Schema validation error: {e}")
        return False
    except Exception as e:
        print(f"Error loading schema: {e}")
        return False

