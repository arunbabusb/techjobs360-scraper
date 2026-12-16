#!/usr/bin/env bash
# Read-only speed audit of both sites. Writes stats/speed_audit/*.json
set -u
OUT=stats/speed_audit; mkdir -p $OUT
TJ=(https://www.techjobs360.com/ https://www.techjobs360.com/jobs/ JOB https://www.techjobs360.com/in-hand-salary-calculator/)
AV=(https://www.avoltium.in/ https://www.avoltium.in/2026/12/11/ai-engineering-basics-lesson-1-what-an-ai-engineer-does/ https://www.avoltium.in/pump-power-calculator/ https://www.avoltium.in/free-courses/)
echo "== server response (curl, 3 tries each)"
for u in "${TJ[@]}" "${AV[@]}"; do [ "$u" = JOB ] && continue
  for i in 1 2 3; do curl -s -o /dev/null -A 'Mozilla/5.0 Chrome/131' -w "$u  %{http_code} ttfb %{time_starttransfer}s total %{time_total}s size %{size_download}\n" "$u"; done
  curl -sI -A 'Mozilla/5.0 Chrome/131' "$u" | grep -i -E '^(cf-cache-status|x-litespeed-cache|x-cache|server|cache-control|x-ac|age):' | sed 's/^/    /'
done
echo "== inventory (real browser)"
python tools/speed_audit/inventory.py $OUT/inventory.json "${TJ[@]}" "${AV[@]}"
echo "== phone study"
python tools/speed_audit/mobile_study.py $OUT "${TJ[@]}" https://www.techjobs360.com/category/software-engineering/ "${AV[@]}" || echo "phone study failed"
echo "== lighthouse"
JOBURL=$(python -c "import json;print(next((r['url'] for r in json.load(open('$OUT/inventory.json')) if '/job/' in r['url']), ''))")
for u in "${TJ[@]}" "${AV[@]}"; do [ "$u" = JOB ] && u="$JOBURL"; [ -z "$u" ] && continue
  slug=$(echo "$u" | sed -E 's#https?://(www\.)?##; s#[^a-zA-Z0-9]+#_#g' | cut -c1-60)
  for mode in mobile desktop; do
    for run in 1 2; do
      if [ $mode = desktop ]; then P="--preset=desktop"; else P=""; fi
      npx -y lighthouse@12 "$u" $P --only-categories=performance --output=json --output-path=$OUT/lh_${slug}_${mode}_${run}.json --quiet --chrome-flags="--headless=new --no-sandbox" >/dev/null 2>&1 || echo "lighthouse failed $u $mode"
    done
  done
done
python - <<'PY'
import json, glob, os, statistics as st
rows = {}
for f in sorted(glob.glob('stats/speed_audit/lh_*.json')):
    try: d = json.load(open(f))
    except Exception: continue
    key = os.path.basename(f).rsplit('_', 1)[0]
    a = d['audits']
    rows.setdefault(key, []).append({'url': d['finalDisplayedUrl'], 'score': round((d['categories']['performance']['score'] or 0)*100),
      'fcp': a['first-contentful-paint']['numericValue']/1000, 'lcp': a['largest-contentful-paint']['numericValue']/1000,
      'tbt': a['total-blocking-time']['numericValue'], 'cls': a['cumulative-layout-shift']['numericValue'],
      'si': a['speed-index']['numericValue']/1000, 'bytes': a['total-byte-weight']['numericValue']/1024,
      'rb': [ (i['url'], i.get('wastedMs')) for i in a.get('render-blocking-resources',{}).get('details',{}).get('items',[])],
      'unused_css': a.get('unused-css-rules',{}).get('details',{}).get('overallSavingsBytes'),
      'unused_js': a.get('unused-javascript',{}).get('details',{}).get('overallSavingsBytes')})
summary = {}
for k, rs in rows.items():
    med = {m: round(st.median([r[m] for r in rs]), 2) for m in ('score','fcp','lcp','tbt','cls','si','bytes')}
    med['url'] = rs[0]['url']; med['render_blocking'] = rs[0]['rb']; med['unused_css_kb'] = (rs[0]['unused_css'] or 0)//1024; med['unused_js_kb'] = (rs[0]['unused_js'] or 0)//1024
    summary[k] = med
    print(f"{k}: score {med['score']} FCP {med['fcp']}s LCP {med['lcp']}s TBT {med['tbt']}ms CLS {med['cls']} SI {med['si']}s weight {med['bytes']:.0f} KB unusedCSS {med['unused_css_kb']} KB unusedJS {med['unused_js_kb']} KB render-blocking {len(med['render_blocking'])}")
json.dump(summary, open('stats/speed_audit/lighthouse_summary.json','w'), indent=1)
PY
