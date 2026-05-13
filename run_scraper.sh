#!/bin/bash
# TechJobs360 Scraper — cPanel-friendly cron runner
# Works with NO terminal/SSH access — just File Manager + Cron Jobs.
#
# How to install on cPanel (no terminal needed):
#   1. Upload techjobs360-FINAL-MAY2026.zip to your home folder via File Manager
#   2. Right-click the zip → "Extract" → extract into ~/techjobs360-scraper/
#   3. cPanel → Cron Jobs → add:
#        30 */6 * * * /bin/bash /home/YOURUSER/techjobs360-scraper/run_scraper.sh
#
# The first cron run will auto-install Python dependencies (takes ~2 min).
# Every run after that is fast.

# ── WordPress credentials ───────────────────────────────────────
export WP_URL="https://www.techjobs360.com"
export WP_USERNAME="admin"
export WP_APP_PASSWORD="IxcQ R3em EsWt iYuq 9FYx 7jQB"

# ── Optional API keys (leave blank if not using) ────────────────
export JSEARCH_API_KEY=""
export ADZUNA_APP_ID=""
export ADZUNA_APP_KEY=""
export REED_API_KEY=""

# ── Pick up files relative to this script ───────────────────────
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# ── Auto-install Python dependencies on first run ───────────────
# A marker file prevents re-installing every cron run.
if [ ! -f .deps_installed ]; then
    echo "First run — installing Python dependencies..." >> scraper.log
    pip3 install --user --quiet -r requirements.txt >> scraper.log 2>&1 \
        || python3 -m pip install --user --quiet -r requirements.txt >> scraper.log 2>&1
    if [ $? -eq 0 ]; then
        touch .deps_installed
        echo "Dependencies installed OK" >> scraper.log
    else
        echo "WARNING: Could not auto-install dependencies. Contact host." >> scraper.log
    fi
fi

# ── Make sure pip --user packages are on PATH ───────────────────
export PYTHONUSERBASE="$HOME/.local"
export PATH="$HOME/.local/bin:$PATH"

# ── Run scraper ─────────────────────────────────────────────────
echo "========================================" >> scraper.log
echo "Run started: $(date)" >> scraper.log
echo "========================================" >> scraper.log

python3 job_scraper.py >> scraper.log 2>&1

echo "Run finished: $(date)" >> scraper.log
