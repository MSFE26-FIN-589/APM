"""Build the interactive amCharts page (charts/index.html) from the model outputs.

Re-run after the models are re-run:  python charts/build_charts.py
Then render PNGs:                     python charts/render_pngs.py
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'charts' / 'index.html'


def ym(d):
    return pd.Timestamp(d).strftime('%Y-%m')


# ---------------------------------------------------------------- macro data
def load_cpi(panel):
    c = pd.read_excel(ROOT / panel, 'Raw_Monthly', index_col=0, parse_dates=True)['CPI'].dropna()
    c.index = c.index.to_period('M')
    return c


def cpi_fc_yoy(cpi, fc_file):
    f = pd.read_excel(ROOT / fc_file, 'CPI_Forecast')
    rows = []
    for _, r in f.iterrows():
        p = pd.Timestamp(r['date']).to_period('M')
        base = cpi[p - 12]
        rows.append({'d': str(p), **{q: round(100 * (r[q] / base - 1), 3)
                                     for q in ['p05', 'p16', 'median', 'p84', 'p95']}})
    return rows


g = pd.read_excel(ROOT / 'Growth_monthly_combined-2.xlsx', 'Raw_Monthly', index_col=0, parse_dates=True)['ISM_NEWORDERS'].dropna()
ism_hist = [{'d': ym(i), 'v': round(float(v), 2)} for i, v in g.loc[:'2026-10-31'].iloc[-36:].items()]
ism_after = [{'d': ym(i), 'v': round(float(v), 2)} for i, v in g.loc['2026-11-01':].items()]

def ism_fc(file):
    f = pd.read_excel(ROOT / file, 'ISM_Forecast')
    return [{'d': ym(r['date']), **{q: round(float(r[q]), 3) for q in ['p05', 'p16', 'median', 'p84', 'p95']}}
            for _, r in f.iterrows()]

cpi_new = load_cpi('Inflation_monthly_combined-2.xlsx')
cpi_old = load_cpi('Inflation_monthly_combined.xlsx')
yoy = (100 * (cpi_new / cpi_new.shift(12) - 1)).dropna().iloc[-36:]

macro = {
    'ism': {'hist': ism_hist, 'after': ism_after, 'fc': ism_fc('ISM_BVAR_Forecast-2.xlsx'),
            'old': ism_fc('ISM_BVAR_Forecast.xlsx')},
    'cpi': {'hist': [{'d': str(p), 'v': round(float(v), 3)} for p, v in yoy.items()],
            'fc': cpi_fc_yoy(cpi_new, 'CPI_LassoCV_Forecast-2.xlsx'),
            'old': cpi_fc_yoy(cpi_old, 'CPI_LassoCV_Forecast.xlsx')},
}

# ---------------------------------------------------------------- Cigna data
# Bloomberg "Financial Analysis" segment report, CI US Equity, pulled 23 Nov 2026
# (New Idea/Monte carlo/cigna.PDF). 2026-27 are Bloomberg consensus estimates.
years = [str(y) for y in range(2019, 2028)]
est = {'2026', '2027'}
# Adjusted revenue, company basis ($bn), 2019-25; 2026-27E from the segment revenue estimates
evernorth_rev = [96.447, 116.130, 131.912, 140.335, 153.499, 202.155, 234.953, 247.102, 259.924]
health_rev = [36.519, 41.135, 44.652, 45.036, 51.205, 52.914, 47.163, 46.532, 46.030]
# Adjusted pre-tax income ($bn)
evernorth_pti = [5.092, 5.363, 5.818, 6.127, 6.442, 7.001, 7.221, 6.944, 7.145]
health_pti = [3.831, 4.031, 3.609, 4.072, 4.478, 4.229, 4.153, 4.615, 4.964]
# Adjusted operating margin (%)
evernorth_margin = [5.3, 4.6, 4.4, 4.4, 4.2, 3.5, 3.1, 2.78, 2.73]
health_margin = [10.5, 9.9, 8.1, 9.0, 8.7, 8.0, 8.8, 9.9, 10.77]
# Medical loss ratio (%) and total medical membership (millions)
mlr = [80.8, 78.3, 84.0, 81.7, 81.3, 83.2, 84.4, 84.32, 83.97]
members = [17.137, 16.650, 17.081, 18.004, 19.780, 19.147, 18.118, 18.442, 18.328]

def label(y):
    return y + 'E' if y in est else y

cigna = {
    'seg': [{'y': label(y), 'est': y in est, 'ev': evernorth_rev[i], 'hc': health_rev[i],
             'evp': evernorth_pti[i], 'hcp': health_pti[i], 'evm': evernorth_margin[i],
             'hcm': health_margin[i], 'mlr': mlr[i], 'mem': members[i]} for i, y in enumerate(years)],
    'share': [{'n': 'Express Scripts (Cigna)', 'v': 31}, {'n': 'CVS Caremark', 'v': 26},
              {'n': 'Optum Rx', 'v': 23}, {'n': 'All others', 'v': 20}],
    # Football field. Analyst low (~$297) read from the bar geometry on presentation slide 6.
    'field': [
        {'c': 'Monte Carlo (5th–95th pct.)', 'lo': 158, 'hi': 603, 'mid': 342, 'midl': 'Median'},
        {'c': 'DCF, long term (bear–bull)', 'lo': 260, 'hi': 502, 'mid': 416, 'midl': 'Base'},
        {'c': 'Analyst targets (low–high)', 'lo': 297, 'hi': 400, 'mid': 343, 'midl': 'Average'},
        {'c': 'Own P/E history, 8–11x', 'lo': 264, 'hi': 363, 'mid': None, 'midl': ''},
        {'c': '6–9 month scenarios (P/E)', 'lo': 240, 'hi': 366, 'mid': 318, 'midl': 'Weighted target'},
    ],
    'scen': [
        {'c': 'DCF stress test (not weighted)', 'v': 121},
        {'c': 'DCF bear · 25%', 'v': 260},
        {'c': 'DCF base · 50%', 'v': 416},
        {'c': 'DCF bull · 25%', 'v': 502},
        {'c': 'P/E bear · 25% (8x, EPS −10%)', 'v': 240},
        {'c': 'P/E base · 50% (10x)', 'v': 333},
        {'c': 'P/E bull · 25% (11x)', 'v': 366},
    ],
    'rel': [
        # PEG: Walmart from Bloomberg (4.62x); Cigna = 8.2x forward P/E / 8.5% 2027 consensus EPS growth
        {'m': 'PEG ratio (P/E ÷ growth)', 'u': 'x', 'wmt': 4.6, 'ci': 1.0, 'better': 'lower', 'fmt': '#,##0.0'},
        {'m': 'EV / EBITDA', 'u': 'x', 'wmt': 23.4, 'ci': 7.1, 'better': 'lower'},
        {'m': 'Free-cash-flow yield', 'u': '%', 'wmt': 1.3, 'ci': 11.5, 'better': 'higher'},
        {'m': 'Upside to target', 'u': '%', 'wmt': 4, 'ci': 18, 'better': 'higher'},
    ],
    # Bloomberg FA > BBG Adj Highlights screen, 23 Nov 2026 (bloomberg charts/ folder)
    'fin': [{'y': y, 'est': y.endswith('E'), 'eps': e, 'fcf': f} for y, e, f in [
        ('2022', 19.38, 7.361), ('2023', 21.65, 10.240), ('2024', 22.08, 8.957), ('2025', 22.80, 8.389),
        ('2026E', 30.67, 6.711), ('2027E', 33.29, 8.844)]],
    # Bloomberg RV screen (BI peers), 23 Nov 2026
    'peers': [
        {'m': 'Forward P/E', 'u': 'x', 'better': 'lower', 'v': [8.19, 14.50, 12.59]},
        {'m': 'EV / EBITDA', 'u': 'x', 'better': 'lower', 'v': [6.76, 11.07, 10.50]},
        {'m': 'Return on equity', 'u': '%', 'better': 'higher', 'v': [16.06, 18.25, 13.04]},
        {'m': 'Dividend yield', 'u': '%', 'better': 'higher', 'v': [2.29, 2.70, 1.81]},
    ],
    'peerNames': ['Cigna', 'UnitedHealth', 'Elevance'],
    # Bloomberg ANR screen, 23 Nov 2026: individual 12-month targets shown (25 with a target)
    'targets': [390, 400, 354, 346, 340, 350, 304, 335, 340, 360, 375, 320, 338, 320, 315, 315,
                361, 362, 320, 365, 347, 297, 332, 339.6, 352],
    # CI_Valuation.xlsx, Summary: base-case value per share by target margin x WACC
    'sens': {'wacc': ['7.8% (team CAPM)', '8.3% (Bloomberg)', '9.0%'],
             'margin': ['3.0%', '3.4%', '3.7% (base)', '4.0%'],
             'v': [[363, 319, 273], [424, 375, 322], [470, 416, 359], [516, 457, 396]]},
}
bins = [(290, 310), (310, 330), (330, 350), (350, 370), (370, 390), (390, 410)]
cigna['tbins'] = [{'a': a, 'b': b, 'n': sum(a <= t < b for t in cigna['targets'])} for a, b in bins]
assert sum(b['n'] for b in cigna['tbins']) == len(cigna['targets'])

data = {'macro': macro, 'cigna': cigna}
tpl = (ROOT / 'charts' / 'template.html').read_text(encoding='utf-8')
OUT.write_text(tpl.replace('/*__DATA__*/null', json.dumps(data, separators=(',', ':'))), encoding='utf-8')
print('Wrote', OUT)

# Two-page infographic summary uses the same data.
IG = ROOT / 'charts' / 'infographic.html'
ig_tpl = (ROOT / 'charts' / 'infographic_template.html').read_text(encoding='utf-8')
IG.write_text(ig_tpl.replace('/*__DATA__*/null', json.dumps(data, separators=(',', ':'))), encoding='utf-8')
print('Wrote', IG)
