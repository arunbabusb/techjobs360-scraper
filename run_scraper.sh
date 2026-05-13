#!/bin/bash
# TechJobs360 Scraper - Cron Runner Script
# Runs on cPanel server at: /home/techjobs/techjobs360-scraper/

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# ---------------------------------------------------------------
# WordPress credentials
# WP_URL uses http://127.0.0.1 (localhost) to bypass QUIC.cloud
# CDN which blocks REST API calls from bots/scrapers.
# ---------------------------------------------------------------
export WP_URL="http://127.0.0.1"
export WP_USERNAME="admintech"
export WP_APP_PASSWORD="PGtv jIHn sa1D 9X8f Hur0 3wZo"

# Logs directory
mkdir -p "$SCRIPT_DIR/logs"
LOG="$SCRIPT_DIR/logs/scraper.log"
ERRLOG="$SCRIPT_DIR/logs/scraper_errors.log"

echo "[$(date '+%Y-%m-%d %H:%M:%S')] ===== Scraper started =====" >> "$LOG"

# Use virtualenv if available, otherwise fall back to system python3
if [ -f "$SCRIPT_DIR/venv/bin/python3" ]; then
    PYTHON="$SCRIPT_DIR/venv/bin/python3"
else
    PYTHON="$(command -v python3)"
fi

if [ -z "$PYTHON" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: python3 not found" >> "$LOG"
    exit 1
fi

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Using Python: $PYTHON" >> "$LOG"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] WP_URL: $WP_URL" >> "$LOG"

# Run scraper; capture exit code
"$PYTHON" job_scraper.py >> "$LOG" 2>> "$ERRLOG"
EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ERROR: scraper exited with code $EXIT_CODE — check logs/scraper_errors.log" >> "$LOG"
else
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ===== Scraper finished OK =====" >> "$LOG"
fi

exit $EXIT_CODE
