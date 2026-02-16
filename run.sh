#!/usr/bin/env bash
# One script to install deps, create dirs, and run. No database.
# Usage: ./run.sh [setup|scrape|ui|api]

set -e
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

VENV_DIR="$PROJECT_ROOT/.venv"
PYTHON="${VENV_DIR}/bin/python"
PIP="${VENV_DIR}/bin/pip"

do_setup() {
  echo "=== Creating venv (if missing) ==="
  if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
  fi
  echo "=== Installing requirements ==="
  "$PIP" install -q -r requirements.txt
  echo "=== Creating output and data dirs ==="
  mkdir -p "$PROJECT_ROOT/output"
  mkdir -p "$PROJECT_ROOT/data/raw" "$PROJECT_ROOT/data/processed" "$PROJECT_ROOT/data/reports"
  echo "=== Setup done. Run ./run.sh scrape or ./run.sh ui next. ==="
}

do_scrape() {
  do_setup
  echo "=== Running conference scraper (next 12 months) ==="
  export PYTHONPATH="$PROJECT_ROOT"
  "$PYTHON" scripts/scrape_conferences.py
}

do_ui() {
  do_setup
  echo "=== Starting UI (Streamlit) ==="
  export PYTHONPATH="$PROJECT_ROOT"
  "$VENV_DIR/bin/streamlit" run ui/app.py --server.port 8501
}

do_api() {
  do_setup
  echo "=== Starting API ==="
  export PYTHONPATH="$PROJECT_ROOT"
  "$VENV_DIR/bin/uvicorn" api.main:app --reload --host 0.0.0.0 --port 8000
}

case "${1:-setup}" in
  setup)  do_setup ;;
  scrape) do_scrape ;;
  ui)     do_ui ;;
  api)    do_api ;;
  *)
    echo "Usage: $0 {setup|scrape|ui|api}"
    echo "  setup  - install deps, create dirs (no database)"
    echo "  scrape - run conference scraper, save to output/"
    echo "  ui     - run Streamlit UI on port 8501"
    echo "  api    - run FastAPI on port 8000"
    exit 1
    ;;
esac
