#!/usr/bin/env bash
cd "$(dirname "$0")/.."
python scripts/smoke_test.py "${1:-http://localhost:8000}"
