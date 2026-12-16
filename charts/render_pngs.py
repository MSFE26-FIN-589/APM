"""Render each chart on charts/index.html to a PNG with headless Chrome.

Usage: python charts/render_pngs.py   (after python charts/build_charts.py)
Output: figures/charts/<name>.png at 2x resolution, light theme.
"""
import subprocess
import sys

from PIL import Image
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = (ROOT / 'charts' / 'index.html').as_uri()
OUT = ROOT / 'figures' / 'charts'
OUT.mkdir(parents=True, exist_ok=True)
CHROME = next(p for p in [
    Path(r'C:/Program Files/Google/Chrome/Application/chrome.exe'),
    Path(r'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')] if p.exists())

# card id -> (output name, width, height, font size) in CSS pixels.
# Widths are chosen so chart text prints at about 7-8 pt at the size each figure has in the report.
CHARTS = {
    'ism': ('ism_forecast', 1000, 460, 15),
    'cpi': ('cpi_forecast', 1000, 460, 15),
    'rev': ('forecast_revisions', 1000, 400, 15),
    'segrev': ('cigna_segment_revenue', 620, 440, 19),
    'segpti': ('cigna_segment_pretax_income', 620, 440, 19),
    'margin': ('cigna_segment_margins', 620, 440, 19),
    'share': ('pbm_market_share', 620, 440, 19),
    'mlr': ('cigna_mlr_membership', 1000, 380, 15),
    'field': ('cigna_football_field', 1000, 420, 15),
    'scen': ('cigna_scenarios', 900, 480, 15),
    'rel': ('wmt_vs_ci_valuation', 1000, 320, 15),
    'fin': ('cigna_eps_fcf', 1000, 380, 15),
    'peers': ('cigna_peer_valuation', 1000, 320, 15),
    'anr': ('cigna_analyst_targets', 620, 440, 19),
    'sens': ('cigna_dcf_sensitivity', 620, 440, 19),
}

SCALE = 2
PAD = 8  # body padding above the chart in PNG mode (CSS px)

for cid, (name, w, h, fs) in CHARTS.items():
    if len(sys.argv) > 1 and cid not in sys.argv[1:]:
        continue
    target = OUT / f'{name}.png'
    # Headless Chrome's --window-size is larger than the page viewport, so the chart height is
    # passed explicitly (?h=) and the screenshot is taken in a taller window, then cropped.
    cmd = [str(CHROME), '--headless=new', '--disable-gpu', '--hide-scrollbars',
           f'--force-device-scale-factor={SCALE}', f'--window-size={w},{h + 240}',
           '--virtual-time-budget=6000', f'--screenshot={target}',
           f'{PAGE}?png={cid}&theme=light&h={h}&fs={fs}']
    # Headless Chrome occasionally stalls; a timeout plus retry keeps the batch moving.
    for attempt in range(3):
        try:
            subprocess.run(cmd, check=True, capture_output=True, timeout=60)
            break
        except subprocess.TimeoutExpired:
            print('timeout, retrying', cid)
    else:
        raise RuntimeError(f'could not render {cid}')
    with Image.open(target) as im:
        im.crop((0, 0, im.width, (h + 2 * PAD) * SCALE)).save(target)
    print('wrote', target.relative_to(ROOT))
