import re
import base64

with open('live_rendered_calc.html', 'r', encoding='utf-8') as f:
    html = f.read()

m = re.search(r'id="tj360-core-calculator-engine"[^>]*src="data:text/javascript;base64,([^"]+)"', html)
if m:
    b64 = m.group(1)
    decoded = base64.b64decode(b64).decode('utf-8')
    print('Decoded length:', len(decoded))
    print('First 300 chars:\n', decoded[:300])
    print('Has <p>:', '<p>' in decoded)
    print('Has tjCalc:', 'window.tjCalc' in decoded)
    print('Has tjSyncSlider:', 'window.tjSyncSlider' in decoded)
    with open('decoded_core_engine.js', 'w', encoding='utf-8') as f_out:
        f_out.write(decoded)
else:
    print('Did not find data:text/javascript for engine')
