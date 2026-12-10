import openpyxl, json, sys, collections
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
league = json.load(open(sys.argv[2]))
owners = [o[0] for o in league['owners']]

TEAM_SHEETS = ['Broncos Country', 'Team 10', 'Swaggy Ps', 'Straight Cash Homie', 'Colorrush Enthusiasts', 'Dansby Boys', 'EC Bahia']
def norm(t):
    t = t.strip()
    return {'Swaggy Ps': "Swaggy P's", 'Color Rush Enthusiasts': 'Colorrush Enthusiasts'}.get(t, t)

games = []
for sh in TEAM_SHEETS:
    ws = wb[sh]
    for r in ws.iter_rows(min_row=2, values_only=True):
        if r[0] is None: continue
        games.append(dict(team=norm(sh), opp=norm(r[0]), y=int(r[1]), wk=int(r[2]), res=r[3], pf=float(r[4]), pa=float(r[5]), kp=float(r[6])))
print('team-game rows', len(games))

# 1. internal: result consistent with score
for g in games:
    exp = 'Win' if g['pf'] > g['pa'] else 'Loss' if g['pf'] < g['pa'] else 'Tie'
    if exp != g['res']: print('RESULT MISMATCH', g)

# 2. symmetry: each game appears for both teams with mirrored scores
idx = {(g['y'], g['wk'], g['team']): g for g in games}
for g in games:
    o = idx.get((g['y'], g['wk'], g['opp']))
    if not o: print('MISSING MIRROR', g); continue
    if o['opp'] != g['team'] or o['pf'] != g['pa'] or o['pa'] != g['pf']:
        print('MIRROR MISMATCH', g, o)

# 3. one game per team per week
c = collections.Counter((g['y'], g['wk'], g['team']) for g in games)
print('dupes', [k for k, v in c.items() if v > 1])

# 4. season tables vs game logs
for yr in ('2025', '2026'):
    ws = wb[yr]
    for r in ws.iter_rows(min_row=1, values_only=True):
        if not r[1] or r[2] == 'W': continue
        t = norm(r[1]); gs = [g for g in games if g['team'] == t and g['y'] == int(yr)]
        calc = (sum(g['res'] == 'Win' for g in gs), sum(g['res'] == 'Loss' for g in gs), sum(g['pf'] for g in gs), sum(g['pa'] for g in gs), sum(g['kp'] for g in gs))
        sheet = (int(r[2]), int(r[3]), float(r[4]), float(r[5]), float(r[6]))
        print(yr, t, 'sheet', sheet, 'games', calc, '' if calc == sheet else '<<< DIFF')

# 5. historical pool play table vs game logs
ws = wb['Historical Steeze']
for r in ws.iter_rows(min_row=3, values_only=True):
    if not r[1]: continue
    t = norm(r[1]); gs = [g for g in games if g['team'] == t]
    calc = (sum(g['res'] == 'Win' for g in gs), sum(g['res'] == 'Loss' for g in gs), sum(g['pf'] for g in gs), sum(g['pa'] for g in gs))
    sheet = (int(r[2]), int(r[3]), float(r[5]), float(r[6]))
    print('HIST', t, 'sheet', sheet, 'games', calc, '' if calc == sheet else '<<< DIFF')

# 6. match steeze scores to league weekly scores (2023-2025) to confirm owners
G = league['games']
wk_score = collections.defaultdict(dict)
for g in G:
    if g[1] != 0: continue
    wk_score[(g[0], g[2])][g[3]] = g[5]; wk_score[(g[0], g[2])][g[6]] = g[8]
owner_votes = collections.defaultdict(collections.Counter)
nomatch = []
for g in games:
    if g['y'] > 2025: continue
    sc = wk_score.get((g['y'], g['wk']), {})
    hits = [owners[o] for o, s in sc.items() if s == g['pf']]
    if len(hits) == 1: owner_votes[g['team']][hits[0]] += 1
    elif not hits: nomatch.append(g)
    else: owner_votes[g['team']]['ambiguous:' + '/'.join(hits)] += 1
for t, v in owner_votes.items(): print('OWNER', t, dict(v))
print('NO LEAGUE MATCH', len(nomatch))
for g in nomatch: print('   ', g)
json.dump(games, open(sys.argv[3], 'w'))
