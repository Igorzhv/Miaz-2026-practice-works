#!/usr/bin/env bash
# Застосовує db/schema.sql до БД з DATABASE_URL (.env)
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] && export $(grep -v '^#' .env | xargs)
psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f db/schema.sql
echo "OK: схему застосовано"
