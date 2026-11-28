#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install -r requirements-lock.txt
npm ci --prefix frontend --include=dev --no-audit --no-fund
npm run build --prefix frontend
test -s static/app/index.html
