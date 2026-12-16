#!/usr/bin/env bash
set -u
OUT=stats/speed_audit; mkdir -p $OUT
python tools/speed_audit/tap2.py $OUT
