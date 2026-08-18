#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="/Users/junlezhong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
HUGO="/opt/homebrew/bin/hugo"
PORT="${PORT:-1315}"

cd "$ROOT"

cleanup() {
  if [[ -n "${PDF_WATCH_PID:-}" ]]; then
    kill "$PDF_WATCH_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT INT TERM

echo "Starting CV PDF watcher..."
"$PYTHON" scripts/watch_cv_pdf.py &
PDF_WATCH_PID=$!

echo "Starting Hugo server at http://localhost:${PORT}/"
"$HUGO" server --port "$PORT" --baseURL "http://localhost:${PORT}/" --noBuildLock --ignoreCache --disableFastRender
