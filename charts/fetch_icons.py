"""Resolve the icon keywords used in infographic.html once (AntV's icon search service) and save them
inline in infographic_icons.js, so the infographic renders the same every time without network lookups."""
import json, re, urllib.parse, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = 'https://www.weavefox.cn/api/v1/infographic/icon'
keys = sorted(set(re.findall(r'^\s+icon (.+?)\s*$', (HERE / 'infographic.html').read_text(encoding='utf-8'), re.M)))
icons = {}
for k in keys:
    with urllib.request.urlopen(f'{API}?{urllib.parse.urlencode({"text": k, "topK": 1})}', timeout=30) as r:
        url = json.load(r)['data'][0]
    with urllib.request.urlopen(url, timeout=30) as r:
        svg = r.read().decode('utf-8')
    icons[k] = 'data:image/svg+xml,' + urllib.parse.quote(svg, safe='')
    print('icon', k)
(HERE / 'infographic_icons.js').write_text('window.IG_ICONS = ' + json.dumps(icons, indent=1) + ';\n', encoding='utf-8')
