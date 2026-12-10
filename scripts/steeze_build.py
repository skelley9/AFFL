"""Build site/steeze.json from the Steezepot workbook, with every score cross-checked.
Usage: steeze_build.py <steeze.xlsx> <league data.json> <out.json>"""
import openpyxl, json, sys, collections
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
league = json.load(open(sys.argv[2]))
OWN = {o[0]: i for i, o in enumerate(league['owners'])}

def norm(t):
    t = str(t).strip()
    return {'Swaggy Ps': "Swaggy P's", 'Color Rush Enthusiasts': 'Colorrush Enthusiasts', 'Colorrush Enthusiasts': 'Colorrush Enthusiasts'}.get(t, t)

# Steeze franchise -> league manager (confirmed below by matching every 2023-25 score to the league scoreboard)
MANAGER = {'Broncos Country': 'Colin Ridge', 'Team 10': 'Nevin Kelley', "Swaggy P's": 'Jackson Kelley',
           'Straight Cash Homie': 'Seamus Kelley', 'Colorrush Enthusiasts': 'Brandon Walsh', 'Dansby Boys': 'Matthew Hennessey', 'EC Bahia': 'Bernardo Costa'}
DISPLAY = {'Colorrush Enthusiasts': 'Color Rush Enthusiasts'}  # name as written on the history/Steezegiving tabs

SHEETS = ['Broncos Country', 'Team 10', 'Swaggy Ps', 'Straight Cash Homie', 'Colorrush Enthusiasts', 'Dansby Boys', 'EC Bahia']
rows = []
for sh in SHEETS:
    for r in wb[sh].iter_rows(min_row=2, values_only=True):
        if r[0] is None: continue
        rows.append(dict(team=norm(sh), opp=norm(r[0]), y=int(r[1]), wk=int(r[2]), res=r[3], pf=float(r[4]), pa=float(r[5]), kp=float(r[6])))

# league weekly scores by (year, week, manager index), regular season only
lg = {}
for g in league['games']:
    if g[1] != 0: continue
    lg[(g[0], g[2], g[3])] = g[5]; lg[(g[0], g[2], g[6])] = g[8]

fixes = []
# --- one known conflict: 2025 Wk 9 Colorrush vs Broncos
for r in rows:
    if r['y'] == 2025 and r['wk'] == 9 and {r['team'], r['opp']} == {'Colorrush Enthusiasts', 'Broncos Country'}:
        if r['team'] == 'Colorrush Enthusiasts' and r['pf'] != 104: fixes.append(('Colorrush 2025 Wk 9 score on its own sheet', r['pf'], 104)); r['pf'] = 104.0
        if r['team'] == 'Broncos Country' and r['pa'] != 104: fixes.append(('Colorrush 2025 Wk 9 score on Broncos sheet', r['pa'], 104)); r['pa'] = 104.0

# --- checks
errors = []
idx = {(r['y'], r['wk'], r['team']): r for r in rows}
for r in rows:
    exp = 'Win' if r['pf'] > r['pa'] else 'Loss' if r['pf'] < r['pa'] else 'Tie'
    if exp != r['res']: errors.append(('result', r))
    o = idx.get((r['y'], r['wk'], r['opp']))
    if not o or o['opp'] != r['team'] or o['pf'] != r['pa'] or o['pa'] != r['pf']: errors.append(('mirror', r, o))
    if r['y'] <= 2025:
        mine = lg.get((r['y'], r['wk'], OWN[MANAGER[r['team']]]))
        theirs = lg.get((r['y'], r['wk'], OWN[MANAGER[r['opp']]]))
        if mine != r['pf'] or theirs != r['pa']: errors.append(('league', r, mine, theirs))
if any(v > 1 for v in collections.Counter((r['y'], r['wk'], r['team']) for r in rows).values()): errors.append('dupe')

# one record per game
games = []
seen = set()
for r in sorted(rows, key=lambda r: (r['y'], r['wk'], r['team'])):
    k = (r['y'], r['wk'], frozenset([r['team'], r['opp']]))
    if k in seen: continue
    seen.add(k)
    o = idx[(r['y'], r['wk'], r['opp'])]
    games.append({'y': r['y'], 'wk': r['wk'], 'a': r['team'], 'as': r['pf'], 'akp': r['kp'], 'b': r['opp'], 'bs': r['pa'], 'bkp': o['kp']})

# --- medal rounds (Week 10)
ws = wb['GoldBronze']
grid = [list(r) for r in ws.iter_rows(values_only=True)]
medals = []
for col in range(0, 8, 2):
    y = int(grid[0][col])
    gold = [(norm(grid[r][col]), float(grid[r][col + 1])) for r in (3, 4) if grid[r][col]]
    bronze = [(norm(grid[r][col]), float(grid[r][col + 1])) for r in (7, 8, 9) if r < len(grid) and grid[r][col]]
    mwk = max(r['wk'] for r in rows if r['y'] == y) + 1   # medal round is the week after round robin
    for t, s in gold + bronze:
        if y <= 2025:
            ls = lg.get((y, mwk, OWN[MANAGER[t]]))
            if ls != s: errors.append(('medal vs league', y, t, s, ls))
    medals.append({'y': y, 'wk': mwk, 'gold': [{'t': t, 's': s} for t, s in sorted(gold, key=lambda x: -x[1])],
                   'bronze': [{'t': t, 's': s} for t, s in sorted(bronze, key=lambda x: -x[1])]})

# history tab winners must agree
hist = {int(r[0]): (norm(r[1]), norm(r[2])) for r in wb['GoldBronze History'].iter_rows(min_row=2, max_col=3, values_only=True) if isinstance(r[0], (int, float))}
for m in medals:
    if hist[m['y']] != (m['gold'][0]['t'], m['bronze'][0]['t']): errors.append(('history', m['y'], hist[m['y']]))

# --- Steezegiving
ws = wb['Steezegiving']
sg_rows = [r for r in ws.iter_rows(values_only=True) if any(v is not None for v in r)]
hdr = next(i for i, r in enumerate(sg_rows) if r[0] == 'Team')
yrs = [int(v) for v in sg_rows[hdr][1:] if v]
steezegiving = []
for r in sg_rows[hdr + 1:]:
    if not r[0]: continue
    for y, v in zip(yrs, r[1:]):
        if isinstance(v, (int, float)): steezegiving.append({'y': y, 't': norm(r[0]), 'pts': float(v)})
        elif v == 'NA': steezegiving.append({'y': y, 't': norm(r[0]), 'pts': None})

# --- compare with the sheet's own summary tables (report only)
notes = []
for yr in ('2025', '2026'):
    for r in wb[yr].iter_rows(values_only=True):
        if not r[1] or r[2] == 'W': continue
        t = norm(r[1]); gs = [x for x in rows if x['team'] == t and x['y'] == int(yr)]
        calc = (sum(x['res'] == 'Win' for x in gs), sum(x['res'] == 'Loss' for x in gs), sum(x['pf'] for x in gs), sum(x['pa'] for x in gs), sum(x['kp'] for x in gs))
        sheet = (int(r[2]), int(r[3]), float(r[4]), float(r[5]), float(r[6]))
        if calc != sheet: notes.append((yr, t, 'standings tab', sheet, 'game logs', calc))
for r in wb['Historical Steeze'].iter_rows(min_row=3, values_only=True):
    if not r[1]: continue
    t = norm(r[1]); gs = [x for x in rows if x['team'] == t]
    calc = (sum(x['res'] == 'Win' for x in gs), sum(x['res'] == 'Loss' for x in gs), sum(x['pf'] for x in gs), sum(x['pa'] for x in gs))
    sheet = (int(r[2]), int(r[3]), float(r[5]), float(r[6]))
    if calc != sheet: notes.append(('history tab', t, sheet, 'game logs', calc))

print('FIXES', fixes)
print('ERRORS', errors)
for n in notes: print('NOTE', n)
print('games', len(games), 'medals', [(m['y'], m['gold'][0]['t'], m['bronze'][0]['t']) for m in medals])
print('steezegiving', steezegiving)
rules = [r[0] for r in wb['Rules'].iter_rows(values_only=True) if r[0]]
print('rules', rules)
nick = {o[0]: o[1] for o in league['owners']}
out = {'games': games, 'medals': medals, 'steezegiving': steezegiving,
       'teams': {t: {'display': DISPLAY.get(t, t)} for t in MANAGER}}
json.dump(out, open(sys.argv[3], 'w'), indent=0)
if errors: sys.exit(1)
