"""Render the two infographic pages (charts/infographic.html, built by build_charts.py) to
figures/charts/cigna_thesis_p1.png and _p2.png at US Letter size, 2x."""
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'charts' / 'infographic.html').as_uri()
CHROME = next(p for p in [
    Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe'),
    Path(r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe'),
    Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'),
] if p.exists())
W, H, SCALE = 816, 1056, 2
for n in (1, 2):
    out = ROOT / 'figures' / 'charts' / f'cigna_thesis_p{n}.png'
    cmd = [str(CHROME), '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--force-device-scale-factor={SCALE}',
           f'--window-size={W},{H + 240}', '--virtual-time-budget=8000', f'--screenshot={out}', f'{PAGE}?page={n}']
    for _ in range(3):
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=90)
            break
        except subprocess.TimeoutExpired:
            print('timeout, retrying')
    with Image.open(out) as im:
        im.crop((0, 0, W * SCALE, H * SCALE)).save(out)
    print('wrote', out.relative_to(ROOT))
