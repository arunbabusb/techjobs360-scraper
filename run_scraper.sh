#!/bin/bash
# TechJobs360 Scraper - Cron Runner Script
# Upload this file to your cPanel server at:
#   /home/YOURUSERNAME/techjobs360-scraper/run_scraper.sh
# Then add this cron job in cPanel → Cron Jobs:
#   30 */6 * * * /bin/bash /home/YOURUSERNAME/techjobs360-scraper/run_scraper.sh

# ── WordPress credentials ───────────────────────────────────────
export WP_URL="https://www.techjobs360.com"
export WP_USERNAME="admin"
export WP_APP_PASSWORD="IxcQ R3em EsWt iYuq 9FYx 7jQB"

# ── Optional API keys (leave blank if not using) ────────────────
export JSEARCH_API_KEY=""
export ADZUNA_APP_ID=""
export ADZUNA_APP_KEY=""
export REED_API_KEY=""

# ── Run scraper ─────────────────────────────────────────────────
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "========================================" >> scraper.log
echo "Run started: $(date)" >> scraper.log
echo "========================================" >> scraper.log

python3 job_scraper.py >> scraper.log 2>&1

echo "Run finished: $(date)" >> scraper.log
