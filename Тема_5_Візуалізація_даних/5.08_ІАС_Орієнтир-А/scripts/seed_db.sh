#!/usr/bin/env bash
# Наповнює таблицю incidents навчальними даними (500 записів)
set -euo pipefail
cd "$(dirname "$0")/.."
python db/seed.py
