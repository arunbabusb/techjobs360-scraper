#!/bin/bash
# TechJobs360 Scraper - Cron Runner Script
# Location on server: /home/techjobs/techjobs360-scraper/run_scraper.sh

set -euo pipefail

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Create logs directory if missing
mkdir -p "$SCRIPT_DIR/logs"
LOGFILE="$SCRIPT_DIR/logs/scraper.log"

echo "========================================" >> "$LOGFILE"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Starting scraper run" >> "$LOGFILE"

# ---------------------------------------------------------------------------
# Credentials — edit these or place a .env file alongside this script
# ---------------------------------------------------------------------------
if [ -f "$SCRIPT_DIR/.env" ]; then
    set -a
    # shellcheck disable=SC1091
    source "$SCRIPT_DIR/.env"
    set +a
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Loaded credentials from .env" >> "$LOGFILE"
fi

# Use localhost (bypasses QUIC.cloud CDN which blocks REST API)
# This is REQUIRED for WordPress REST API to work on HeroxHost
export WP_URL="${WP_URL:-http://127.0.0.1}"
export WP_USERNAME="${WP_USERNAME:-}"
export WP_APP_PASSWORD="${WP_APP_PASSWORD:-}"
export WP_HOST="${WP_HOST:-techjobs360.com}"

if [ -z "$WP_USERNAME" ] || [ -z "$WP_APP_PASSWORD" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: WP_USERNAME and WP_APP_PASSWORD must be set in .env" >> "$LOGFILE"
    exit 1
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] WP_URL=$WP_URL" >> "$LOGFILE"

# ---------------------------------------------------------------------------
# Activate Python virtual environment
# ---------------------------------------------------------------------------
if [ -f "$SCRIPT_DIR/venv/bin/activate" ]; then
    # shellcheck disable=SC1091
    source "$SCRIPT_DIR/venv/bin/activate"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Activated venv" >> "$LOGFILE"
elif command -v python3 &>/dev/null; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] No venv found — using system python3" >> "$LOGFILE"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] WARNING: Run setup_on_server.sh to create venv with deps" >> "$LOGFILE"
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: python3 not found. Aborting." >> "$LOGFILE"
    exit 1
fi

# ---------------------------------------------------------------------------
# Run the scraper
# ---------------------------------------------------------------------------
PYTHON_BIN=$(command -v python3 || command -v python)

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Running: $PYTHON_BIN job_scraper.py" >> "$LOGFILE"

if "$PYTHON_BIN" job_scraper.py >> "$LOGFILE" 2>&1; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Scraper finished successfully" >> "$LOGFILE"
else
    EXIT_CODE=$?
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: Scraper exited with code $EXIT_CODE" >> "$LOGFILE"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] Run complete" >> "$LOGFILE"
    exit "$EXIT_CODE"
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Run complete" >> "$LOGFILE"
