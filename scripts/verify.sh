#!/usr/bin/env bash
# Run from anywhere. Requires an already installed venv and frontend lockfile.
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$PWD/.venv/bin/python"
[ -x "$PY" ] || { echo 'Missing .venv; run the installer first.' >&2; exit 1; }
[ -f frontend/package-lock.json ] || { echo 'Missing npm lockfile.' >&2; exit 1; }
echo '=== Python regression suite ==='
"$PY" -m unittest discover -s tests -v
echo '=== Offline agent tool evaluations ==='
"$PY" evals/run_passk_eval.py --provider deterministic --k 3 --output "${TMPDIR:-/tmp}/caliper-eval-$$.json"
echo '=== Locked frontend dependencies, TypeScript and production build ==='
npm ci --prefix frontend --include=dev --no-audit --no-fund
npm run build --prefix frontend
test -s static/app/index.html
echo '=== Real-browser tests against FastAPI production build ==='
(cd frontend && npm exec -- playwright install chromium && npm test)
echo 'All required offline validation gates passed.'
