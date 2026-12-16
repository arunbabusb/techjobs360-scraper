#!/usr/bin/env bash
set -u
OUT=stats/speed_audit; mkdir -p $OUT; rm -f $OUT/lh_*.json
AV=(https://www.avoltium.in/ https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/ https://www.avoltium.in/pump-power-calculator/ https://www.avoltium.in/free-courses/)
for u in "${AV[@]}"; do
  slug=$(echo "$u" | sed -E 's#https?://(www\.)?##; s#[^a-zA-Z0-9]+#_#g' | cut -c1-60)
  for mode in mobile desktop; do for run in 1 2 3; do
    if [ $mode = desktop ]; then P="--preset=desktop"; else P=""; fi
    npx -y lighthouse@12 "$u" $P --only-categories=performance --output=json --output-path=$OUT/lh_${slug}_${mode}_${run}.json --quiet --chrome-flags="--headless=new --no-sandbox" >/dev/null 2>&1 || echo "lighthouse failed $u $mode"
  done; done
done
python - <<'PYX'
import json, glob, os, statistics as st
rows = {}
for f in sorted(glob.glob('stats/speed_audit/lh_*.json')):
    d = json.load(open(f)); key = os.path.basename(f).rsplit('_', 1)[0]; a = d['audits']
    rows.setdefault(key, []).append((round((d['categories']['performance']['score'] or 0)*100), a['first-contentful-paint']['numericValue']/1000, a['largest-contentful-paint']['numericValue']/1000, a['total-blocking-time']['numericValue'], a['cumulative-layout-shift']['numericValue'], a['total-byte-weight']['numericValue']/1024))
for k, rs in rows.items():
    m = lambda i: round(st.median(r[i] for r in rs), 2)
    print('LH', k, 'score', m(0), 'FCP', m(1), 'LCP', m(2), 'TBT', m(3), 'CLS', m(4), 'KB', round(m(5)))
PYX
