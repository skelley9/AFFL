"""Independent re-implementation of every site stat, compared with the JS engine's output.
Usage: check.py clean.json js.json steeze.json affl.xlsx"""
import json, sys, collections, math, statistics, openpyxl
C = json.load(open(sys.argv[1])); J = json.load(open(sys.argv[2])); SZ = json.load(open(sys.argv[3]))
games, seasons = C['games'], C['seasons']
fails = []; checks = 0
def eq(name, a, b, tol=1e-4):
    global checks; checks += 1
    def close(x, y):
        if isinstance(x, (int, float)) and isinstance(y, (int, float)): return abs(x - y) <= tol
        if isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)): return len(x) == len(y) and all(close(p, q) for p, q in zip(x, y))
        return x == y
    if not close(a, b): fails.append((name, a, b))

# owner-perspective rows
rows = []
advanced = lambda g, o: any(x['y'] == g['y'] and x['t'] == 'po' and x['w'] == g['w'] + 1 and o in (x['wo'], x['lo']) for x in games)
for g in games:
    tie = g['ws'] == g['ls']
    if tie and g['t'] == 'po':   # someone advanced from a tied playoff game
        assert advanced(g, g['wo']) and not advanced(g, g['lo']); tie = False
    rows.append(dict(y=g['y'], t=g['t'], w=g['w'], o=g['wo'], opp=g['lo'], pf=g['ws'], pa=g['ls'], res='T' if tie else 'W'))
    rows.append(dict(y=g['y'], t=g['t'], w=g['w'], o=g['lo'], opp=g['wo'], pf=g['ls'], pa=g['ws'], res='T' if tie else 'L'))
reg = [r for r in rows if r['t'] == 'reg']
owners = sorted({s['o'] for s in seasons})
S = {(s['y'], s['o']): s for s in seasons}
years = sorted({s['y'] for s in seasons})
done = [s for s in seasons if s['fin'] is not None]   # seasons whose playoffs are finished

# all-play, weekly highs/lows
week = collections.defaultdict(list)
for r in reg: week[(r['y'], r['w'])].append(r)
ap = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
for k, lst in week.items():
    mx = max(r['pf'] for r in lst); mn = min(r['pf'] for r in lst)
    for r in lst:
        a = ap[(r['y'], r['o'])]
        for x in lst:
            if x is r: continue
            if r['pf'] > x['pf']: a[0] += 1
            elif r['pf'] < x['pf']: a[1] += 1
            else: a[2] += 1
        if r['pf'] == mx: a[3] += 1
        if r['pf'] == mn: a[4] += 1
luck = {}
for s in seasons:
    a = ap[(s['y'], s['o'])]; G = s['W'] + s['L'] + s['T']
    pct_ap = (a[0] + a[2] / 2) / (a[0] + a[1] + a[2])
    luck[(s['y'], s['o'])] = (s['W'] + s['T'] / 2) - pct_ap * G
js_sl = {(x[0], x[1]): x for x in J['seasonLuck']}
for s in seasons:
    k = (s['y'], s['o']); a = ap[k]
    eq(f'luck {k}', js_sl[k][2], luck[k]); eq(f'highs {k}', js_sl[k][4], a[3]); eq(f'lows {k}', js_sl[k][5], a[4])

# league ppg per year (reg season official PF / games)
lppg = {y: sum(s['PF'] for s in seasons if s['y'] == y) / sum(s['W'] + s['L'] + s['T'] for s in seasons if s['y'] == y) for y in years}

# career
finals = [g for g in games if g['t'] == 'po' and g['w'] == 4]
jc = {c['o']: c for c in J['career']}
for o in owners:
    ss = [s for s in seasons if s['o'] == o]
    c = jc[o]
    W = sum(s['W'] for s in ss); L = sum(s['L'] for s in ss); T = sum(s['T'] for s in ss)
    eq(f'career WLT {o}', [c['W'], c['L'], c['T']], [W, L, T]); eq(f'career PF {o}', c['PF'], sum(s['PF'] for s in ss)); eq(f'PA {o}', c['PA'], sum(s['PA'] for s in ss))
    eq(f'titles {o}', c['titles'], sorted(s['y'] for s in ss if s['fin'] == 1))
    eq(f'runnerups {o}', c['runnerUps'], sorted(s['y'] for s in ss if s['fin'] == 2))
    eq(f'lasts {o}', c['lasts'], sorted(s['y'] for s in ss if s['fin'] == s['n']))
    eq(f'topseeds {o}', c['topSeeds'], sorted(s['y'] for s in ss if s['seed'] == 1))
    pfc = sorted(s['y'] for s in ss if s['PF'] == max(x['PF'] for x in seasons if x['y'] == s['y']))
    eq(f'pfCrowns {o}', c['pfCrowns'], pfc)
    po = [r for r in rows if r['o'] == o and r['t'] == 'po']
    eq(f'playoff {o}', c['po'], [sum(r['res'] == 'W' for r in po), sum(r['res'] == 'L' for r in po), sum(r['res'] == 'T' for r in po), sum(r['pf'] for r in po), sum(r['pa'] for r in po)])
    eq(f'poApps {o}', c['poApps'], len({r['y'] for r in po} | {s['y'] for s in ss if s.get('clinch') in ('bye', 'po')}))
    eq(f'finals {o}', c['finals'], sum(1 for g in finals if o in (g['wo'], g['lo'])))
    eq(f'career highs {o}', c['highs'], sum(ap[(s['y'], o)][3] for s in ss))
    eq(f'career luck {o}', c['luck'], sum(luck[(s['y'], o)] for s in ss))
    dss = [s for s in ss if s['fin'] is not None]
    eq(f'avgFin {o}', c['avgFin'], sum(s['fin'] for s in dss) / len(dss) if dss else None)
    G = W + L + T
    eq(f'ppgPlus {o}', c['ppgPlus'], sum((s['PF'] / (s['W'] + s['L'] + s['T']) - lppg[s['y']]) * (s['W'] + s['L'] + s['T']) for s in ss) / G)

# against the record book's own All Time Totals sheet
wb = openpyxl.load_workbook(sys.argv[4], data_only=True)
alias = {'anthony deangelis': 'Anthony DeAngelis', 'jackson kelley': 'Jackson Kelley', 'matt jeannetti': 'Matt Jeannetti'}
sheet_diffs = []
for r in wb['All Time Totals'].iter_rows(min_row=2, values_only=True):
    if not r[0]: continue
    nm = alias.get(r[0].strip().lower(), r[0].strip())
    if nm not in jc: sheet_diffs.append(('unknown name', r[0])); continue
    c = jc[nm]
    # the sheet runs through the last finished season; take out any in-progress season (its regular season only)
    lv = [s for s in seasons if s['o'] == nm and s['fin'] is None]
    sub = lambda k: sum(s[k] for s in lv)
    mine = dict(GP=c['W'] + c['L'] + c['T'] - sub('W') - sub('L') - sub('T'), W=c['W'] - sub('W'), L=c['L'] - sub('L'), T=c['T'] - sub('T'), PF=c['PF'] - sub('PF'), PA=c['PA'] - sub('PA'), seasons=c['n'] - len(lv), rings=len(c['titles']), apps=c['poApps'] - sum(s.get('clinch') in ('bye', 'po') for s in lv), poW=c['po'][0], poL=c['po'][1], poPF=c['po'][3], poPA=c['po'][4])
    theirs = dict(GP=r[1], W=r[2], L=r[3], T=r[4], PF=r[6], PA=r[7], seasons=r[10], rings=r[11], apps=r[12], poW=r[15], poL=r[16], poPF=r[17], poPA=r[18])
    for k in mine:
        if mine[k] != theirs[k]: sheet_diffs.append((nm, k, 'site', mine[k], 'sheet', theirs[k]))

# final standings rule, re-derived here on its own: band by the playoff round you went out in
# (champion, runner-up, semifinal, quarterfinal, wild card, missed), seed inside the band; consolation games never count
for y in years:
    ss = [s for s in seasons if s['y'] == y]
    po = [g for g in games if g['y'] == y and g['t'] == 'po']
    if not any(g['w'] == 4 for g in po):
        eq(f'no finish while live {y}', [s['fin'] for s in ss], [None] * len(ss)); continue
    last_round = {}
    for g in po:
        for o in (g['wo'], g['lo']): last_round[o] = max(last_round.get(o, 0), g['w'])
    f = [g for g in po if g['w'] == 4][0]
    band = lambda o: 6 if o == f['wo'] else 5 if o == f['lo'] else last_round.get(o, 0)
    want = {s['o']: i for i, s in enumerate(sorted(ss, key=lambda s: (-band(s['o']), s['seed'])), 1)}
    for s in ss: eq(f'finish rule {y} {s["o"]}', s['fin'], want[s['o']])

# seeding rule: win% (ties half), then points for; 2016 breaks ties by head-to-head among the tied teams first
for y in years:
    ss = [s for s in seasons if s['y'] == y]
    wp = lambda s: (s['W'] + s['T'] / 2) / (s['W'] + s['L'] + s['T'])
    def h2h(s):
        if y != 2016: return 0
        grp = {x['o'] for x in ss if abs(wp(x) - wp(s)) < 1e-12}
        gs = [g for g in games if g['y'] == y and g['t'] == 'reg' and g['wo'] in grp and g['lo'] in grp and s['o'] in (g['wo'], g['lo'])]
        return sum(1 if g['wo'] == s['o'] and g['ws'] > g['ls'] else .5 if g['ws'] == g['ls'] else 0 for g in gs) / len(gs) if gs else .5
    order = sorted(ss, key=lambda s: (-wp(s), -h2h(s), -s['PF']))
    eq(f'seed rule {y}', [s['o'] for s in sorted(ss, key=lambda s: s['seed'])], [s['o'] for s in order])
    # the 10-team bracket (2014 on): wild cards 7v10 and 8v9, then 1 v 8/9 winner, 2 v 7/10 winner, 3v6, 4v5
    po = [g for g in games if g['y'] == y and g['t'] == 'po']
    if y >= 2014 and y != 2017 and po:   # 2017's pairings fit no record-based seeding; left as logged
        sd = {s['o']: s['seed'] for s in ss}
        pr = lambda w: sorted(tuple(sorted((sd[g['wo']], sd[g['lo']]))) for g in po if g['w'] == w)
        ww = {tuple(sorted((sd[g['wo']], sd[g['lo']]))): sd[g['wo']] for g in po if g['w'] == 1}
        eq(f'bracket wc {y}', pr(1), [(7, 10), (8, 9)])
        eq(f'bracket qf {y}', pr(2), sorted([tuple(sorted((1, ww.get((8, 9), 0)))), tuple(sorted((2, ww.get((7, 10), 0)))), (3, 6), (4, 5)]))

# head to head
h = collections.defaultdict(lambda: [0, 0, 0, 0]); hc = collections.defaultdict(lambda: [0, 0, 0])
for r in rows:
    k = r['o'] + '|' + r['opp']
    if r['t'] in ('reg', 'po'):
        h[k]['WLT'.index(r['res'])] += 1
        if r['t'] == 'po': h[k][3] += 1
    hc[k]['WLT'.index(r['res'])] += 1
eq('h2h keys', sorted(J['h2h']), sorted(h)); [eq(f'h2h {k}', J['h2h'][k], v) for k, v in h.items()]
[eq(f'h2h+cons {k}', J['h2hCons'][k], v) for k, v in hc.items()]

# streaks
def streaks(res):
    out = []
    for o in owners:
        lst = sorted([r for r in reg if r['o'] == o], key=lambda r: (r['y'], r['w']))
        cur = None
        for r in lst:
            if cur and r['res'] == cur[1] and r['res'] != 'T': cur[2] += 1; cur[4] = r
            else:
                if cur and cur[2] >= 2 and cur[1] == res: out.append(cur)
                cur = None if r['res'] == 'T' else [o, r['res'], 1, r, r]
        if cur and cur[2] >= 2 and cur[1] == res: out.append(cur)
    out.sort(key=lambda c: (-c[2], c[3]['y']))
    return [[c[0], c[2], c[3]['y'], c[3]['w'], c[4]['y'], c[4]['w']] for c in out[:8]]
eq('win streak lengths', [x[1] for x in J['streakWin']], [x[1] for x in streaks('W')])
eq('loss streak lengths', [x[1] for x in J['streakLoss']], [x[1] for x in streaks('L')])
eq('top win streaks set', sorted(map(tuple, J['streakWin'][:2])), sorted(map(tuple, streaks('W')[:2])))
eq('top loss streak', J['streakLoss'][0], streaks('L')[0])

# awards
for a in J['awards']:
    y = a['y']; ss = [s for s in seasons if s['y'] == y]
    rs = [r for r in rows if r['y'] == y and r['t'] != 'cons']; gs = [g for g in games if g['y'] == y and g['t'] != 'cons']
    mx = lambda arr, f: [x for x in arr if f(x) == max(f(z) for z in arr)]
    eq(f'aw champ {y}', a['champ'], [s['o'] for s in ss if s['fin'] == 1])
    eq(f'aw ru {y}', a['runnerUp'], [s['o'] for s in ss if s['fin'] == 2])
    eq(f'aw last {y}', a['last'], [s['o'] for s in ss if s['fin'] == s['n']])
    eq(f'aw seed {y}', a['topSeed'], [s['o'] for s in ss if s['seed'] == 1])
    eq(f'aw pf {y}', sorted(a['pfLeader']), sorted(s['o'] for s in mx(ss, lambda s: s['PF'])))
    app = {s['o']: (ap[(y, s['o'])][0] + ap[(y, s['o'])][2] / 2) / sum(ap[(y, s['o'])][:3]) for s in ss}
    eq(f'aw best {y}', sorted(a['bestTeam']), sorted(o for o in app if abs(app[o] - max(app.values())) < 1e-12))
    lk = {s['o']: luck[(y, s['o'])] for s in ss}
    eq(f'aw lucky {y}', sorted(a['lucky']), sorted(o for o in lk if abs(lk[o] - max(lk.values())) < 1e-9))
    eq(f'aw unlucky {y}', sorted(a['unlucky']), sorted(o for o in lk if abs(lk[o] - min(lk.values())) < 1e-9))
    eq(f'aw high {y}', sorted(map(tuple, a['highGame'])), sorted((r['o'], r['pf']) for r in mx(rs, lambda r: r['pf'])))
    eq(f'aw low {y}', sorted(map(tuple, a['lowGame'])), sorted((r['o'], r['pf']) for r in mx(rs, lambda r: -r['pf'])))
    eq(f'aw blowout {y}', sorted(map(tuple, a['blowout'])), sorted((g['wo'], g['ws'] - g['ls']) for g in mx(gs, lambda g: g['ws'] - g['ls'])))
    eq(f'aw heartbreak {y}', sorted(map(tuple, a['heartbreak'])), sorted((r['o'], r['pf']) for r in mx([r for r in rs if r['res'] == 'L'], lambda r: r['pf'])))

# close games
for th, key in ((5, 'close5'), (10, 'close10')):
    for o, W, L, T in J[key]:
        rs = [r for r in rows if r['o'] == o and r['t'] != 'cons' and abs(r['pf'] - r['pa']) < th]
        eq(f'close{th} {o}', [W, L, T], [sum(r['res'] == x for r in rs) for x in 'WLT'])

# halves and week grid must add up to the career record
for o, eW, eL, eT, lW, lL, lT in J['halves']:
    e = [r for r in reg if r['o'] == o and r['w'] <= 6]; l = [r for r in reg if r['o'] == o and r['w'] >= 7]
    eq(f'halves {o}', [eW, eL, eT, lW, lL, lT], [sum(r['res'] == x for r in e) for x in 'WLT'] + [sum(r['res'] == x for r in l) for x in 'WLT'])
    eq(f'halves sum {o}', [eW + lW, eL + lL, eT + lT], [jc[o]['W'], jc[o]['L'], jc[o]['T']])
for o, cells in J['weekGrid']:
    for wk, W, L, T in cells:
        rs = [r for r in reg if r['o'] == o and r['w'] == wk]
        eq(f'weekgrid {o} {wk}', [W, L, T], [sum(r['res'] == x for r in rs) for x in 'WLT'])
    eq(f'weekgrid sum {o}', [sum(c[i] for c in cells) for i in (1, 2, 3)], [jc[o]['W'], jc[o]['L'], jc[o]['T']])
for wk, n, avg in J['byWeek']:
    rs = [r for r in reg if r['w'] == wk]; eq(f'byweek {wk}', [n, avg], [len(rs), sum(r['pf'] for r in rs) / len(rs)])

# hot starts
def start(nw):
    grp = collections.defaultdict(list)
    for s in done:
        rs = [r for r in reg if r['y'] == s['y'] and r['o'] == s['o'] and r['w'] <= nw]
        W, L, T = [sum(r['res'] == x for r in rs) for x in 'WLT']
        grp[f'{W}-{L}' + (f'-{T}' if T else '')].append(s)
    return {k: (len(v), sum(s['fin'] == 1 for s in v), sum(s['fin'] == s['n'] for s in v), sum(s['fin'] for s in v) / len(v)) for k, v in grp.items()}
for nw, key in ((4, 'start4'), (3, 'start3'), (6, 'start6')):
    st = start(nw)
    eq(f'start{nw} groups', sorted(x[0] for x in J[key]), sorted(st))
    for x in J[key]:
        eq(f'start{nw} {x[0]}', x[1:3], list(st[x[0]][:2]))
    eq(f'start{nw} total', sum(x[1] for x in J[key]), len(done))
for k, n, t, l, f in J['start4']: eq(f'start4 detail {k}', [l, f], [start(4)[k][2], start(4)[k][3]])

# seeds
for seed, n, t, fz, avg, lasts in J['seeds']:
    ss = [s for s in done if s['seed'] == seed]
    eq(f'seed {seed}', [n, t, fz, avg, lasts], [len(ss), sum(s['fin'] == 1 for s in ss), sum(s['fin'] <= 2 for s in ss), sum(s['fin'] for s in ss) / len(ss), sum(s['fin'] == s['n'] for s in ss)])

# schedule swap (diagonal must equal the real record; spot-check every cell)
sc = {(r['y'], r['w'], r['o']): r for r in reg}
for y in years:
    ids = [s['o'] for s in seasons if s['y'] == y]; wks = sorted({r['w'] for r in reg if r['y'] == y})
    for a in ids:
        for b in ids:
            W = L = T = 0
            for w in wks:
                opp = sc[(y, w, b)]['opp']; opp = b if opp == a else opp
                m, o2 = sc[(y, w, a)]['pf'], sc[(y, w, opp)]['pf']
                W += m > o2; L += m < o2; T += m == o2
            eq(f'swap {y} {a}|{b}', J['swap'][str(y)][a + '|' + b], [W, L, T])
        eq(f'swap diag {y} {a}', J['swap'][str(y)][a + '|' + a], [S[(y, a)]['W'], S[(y, a)]['L'], S[(y, a)]['T']])

# weekly ranks: final week ordering by wins then PF
for y in years:
    ids = [s['o'] for s in seasons if s['y'] == y]; wks = sorted({r['w'] for r in reg if r['y'] == y})
    tot = {o: [0, 0] for o in ids}
    for w in wks:
        for o in ids:
            r = sc[(y, w, o)]; tot[o][0] += 1 if r['res'] == 'W' else .5 if r['res'] == 'T' else 0; tot[o][1] += r['pf']
        order = sorted(ids, key=lambda o: (-tot[o][0], -tot[o][1]))
        for i, o in enumerate(order): eq(f'rank {y} wk{w} {o}', J['ranks'][str(y)][o][wks.index(w)], i + 1)

# volatility
for o, mean, sd in J['vol']:
    v = []
    for (y, w), lst in week.items():
        avg = sum(r['pf'] for r in lst) / len(lst)
        v += [r['pf'] - avg for r in lst if r['o'] == o]
    eq(f'vol {o}', [mean, sd], [statistics.mean(v), statistics.stdev(v)])

# wins race
for o, pts in J['race']:
    t = 0; exp = []
    for y in years:
        if (y, o) in S: t += S[(y, o)]['W']; exp.append([y, t])
    eq(f'race {o}', pts, exp)

# moves correlation
ms = [s for s in seasons if s['moves'] is not None]
xs = [s['moves'] for s in ms]; ys = [(s['W'] + s['T'] / 2) / (s['W'] + s['L'] + s['T']) for s in ms]
eq('moves n', J['moves'][0], len(ms)); eq('moves r', J['moves'][1], statistics.correlation(xs, ys))

# points-needed bins 2018-25
bins = collections.defaultdict(lambda: [0, 0, 0])
for r in rows:
    if r['t'] != 'cons' and 2018 <= r['y'] <= max(years): bins[int(r['pf'] // 5) * 5]['WLT'.index(r['res'])] += 1
for lo, W, L, T in J['need']: eq(f'need bin {lo}', [W, L, T], bins[lo])

# record lists
nc = [r for r in rows if r['t'] != 'cons']
eq('record high', [x[1] for x in J['recHigh']], sorted((r['pf'] for r in nc), reverse=True)[:10])
eq('record low', [x[1] for x in J['recLow']], sorted(r['pf'] for r in nc)[:10])
eq('record blowout', [x[1] for x in J['recBlow']], sorted((g['ws'] - g['ls'] for g in games if g['t'] != 'cons'), reverse=True)[:10])
eq('record closest', [x[1] for x in J['recClose']], sorted(g['ws'] - g['ls'] for g in games if g['t'] != 'cons' and g['ws'] != g['ls'])[:10])
eq('ties', J['ties'], sum(1 for g in games if g['t'] != 'cons' and g['ws'] == g['ls']))
lk_sorted = sorted(luck.items(), key=lambda kv: -kv[1])
eq('luckiest seasons', [J['lucky'][i][0] for i in range(5)], [k[1] for k, v in lk_sorted[:5]])
eq('unluckiest seasons', [J['unlucky'][i][0] for i in range(5)], [k[1] for k, v in sorted(luck.items(), key=lambda kv: kv[1])[:5]])
for y, o, seed, ws, ls, ru, last, top in J['champs']:
    f = [g for g in finals if g['y'] == y][0]
    eq(f'champ {y}', [o, seed, ws, ls, ru], [f['wo'], S[(y, f['wo'])]['seed'], f['ws'], f['ls'], f['lo']])

# ---------------- Steezepot ----------------
sg = SZ['games']; srows = []
for g in sg:
    srows.append(dict(t=g['a'], opp=g['b'], y=g['y'], wk=g['wk'], pf=g['as'], pa=g['bs'], kp=g['akp']))
    srows.append(dict(t=g['b'], opp=g['a'], y=g['y'], wk=g['wk'], pf=g['bs'], pa=g['as'], kp=g['bkp']))
jt = {t['t']: t for t in J['sz']['table']}
place = {}
for m in SZ['medals']:
    place[m['y']] = {}
    for i, x in enumerate(sorted(m['gold'], key=lambda x: -x['s'])): place[m['y']][x['t']] = i + 1
    for i, x in enumerate(sorted(m['bronze'], key=lambda x: -x['s'])): place[m['y']][x['t']] = 3 + i
for t in SZ['teams']:
    rs = [r for r in srows if r['t'] == t]
    W = sum(r['pf'] > r['pa'] for r in rs); L = sum(r['pf'] < r['pa'] for r in rs)
    x = jt[t]
    eq(f'sz rec {t}', [x['W'], x['L'], x['PF'], x['PA']], [W, L, sum(r['pf'] for r in rs), sum(r['pa'] for r in rs)])
    eq(f'sz gold {t}', x['gold'], [m['y'] for m in SZ['medals'] if max(m['gold'], key=lambda z: z['s'])['t'] == t])
    eq(f'sz silver {t}', x['silver'], [m['y'] for m in SZ['medals'] if min(m['gold'], key=lambda z: z['s'])['t'] == t])
    eq(f'sz bronze {t}', x['bronze'], [m['y'] for m in SZ['medals'] if max(m['bronze'], key=lambda z: z['s'])['t'] == t])
    yrs = sorted({r['y'] for r in rs})
    eq(f'sz years {t}', x['years'], yrs); eq(f'sz avgPlace {t}', x['avgPlace'], sum(place[y][t] for y in yrs) / len(yrs))
    eq(f'sz every team placed {t}', all(t in place[y] for y in yrs), True)
eq('sz place', {int(k): v for k, v in J['sz']['place'].items()}, place)
sgw = {}
for e in SZ['steezegiving']:
    if e['pts'] is None: continue
    if e['y'] not in sgw or e['pts'] > sgw[e['y']][1]: sgw[e['y']] = (e['t'], e['pts'])
for t in SZ['teams']: eq(f'sz steezegiving {t}', jt[t]['sg'], sorted(y for y, (tt, p) in sgw.items() if tt == t))
for y, line in J['sz']['standings']:
    for t, W, L, PF, PA, KP, seed in line:
        rs = [r for r in srows if r['t'] == t and r['y'] == y]
        eq(f'sz st {y} {t}', [W, L, PF, PA, KP], [sum(r['pf'] > r['pa'] for r in rs), sum(r['pf'] < r['pa'] for r in rs), sum(r['pf'] for r in rs), sum(r['pa'] for r in rs), sum(r['kp'] for r in rs)])
    m = [mm for mm in SZ['medals'] if mm['y'] == y][0]
    eq(f'sz gold field {y}', sorted(t for t, *_ in line[:2]), sorted(x['t'] for x in m['gold']))
for k, v in J['sz']['h2h'].items():
    a, b = k.split('|')
    rs = [r for r in srows if r['t'] == a and r['opp'] == b]
    W = sum(r['pf'] > r['pa'] for r in rs); L = sum(r['pf'] < r['pa'] for r in rs)
    for m in SZ['medals']:
        ts = {x['t']: x['s'] for x in m['gold']}
        if a in ts and b in ts: W += ts[a] > ts[b]; L += ts[a] < ts[b]
    eq(f'sz h2h {k}', v, [W, L, 0])


# ---------------- season rankings (Top 25 tab) ----------------
def recs(rs): return [sum(r['res'] == 'W' for r in rs), sum(r['res'] == 'L' for r in rs), sum(r['res'] == 'T' for r in rs)]
def pct3(w, l, t): return (w + t / 2) / (w + l + t) if w + l + t else None
med = {k: statistics.median([r['pf'] for r in lst]) for k, lst in week.items()}
yscores = collections.defaultdict(list)
for r in reg: yscores[r['y']].append(r['pf'])
def share(y, v): return (sum(1 for x in yscores[y] if x < v) + 0.5 * sum(1 for x in yscores[y] if x == v)) / len(yscores[y])
X = {}
for s in seasons:
    k = (s['y'], s['o']); rs = [r for r in reg if (r['y'], r['o']) == k]
    G = s['W'] + s['L'] + s['T']; a = ap[k]
    po = sorted([r for r in rows if (r['y'], r['o']) == k and r['t'] == 'po'], key=lambda r: r['w'])
    pl = sum((1 if r['res'] == 'W' else .5 if r['res'] == 'T' else 0) - share(s['y'], r['pf']) for r in po)
    if s['fin'] is None: band = None
    elif not po: band = 0
    elif po[-1]['w'] == 4: band = 5 if po[-1]['res'] == 'W' else 4
    else: band = po[-1]['w']
    X[k] = dict(s=s, ap=(a[0] + a[2] / 2) / (a[0] + a[1] + a[2]), ppg=s['PF'] / G / lppg[s['y']], pct=(s['W'] + s['T'] / 2) / G,
                diff=(s['PF'] - s['PA']) / G / lppg[s['y']], late=pct3(*recs([r for r in rs if r['w'] >= 7])),
                early3=recs([r for r in rs if r['w'] <= 6]), late3=recs([r for r in rs if r['w'] >= 7]),
                lw=sum(1 for r in rs if r['res'] == 'W' and r['pf'] < med[(r['y'], r['w'])]),
                ul=sum(1 for r in rs if r['res'] == 'L' and r['pf'] > med[(r['y'], r['w'])]),
                pl=pl, la=luck[k] + pl, band=band, done=s['fin'] is not None, champ=s['fin'] == 1, exit=bool(po) and band not in (None, 5),
                poppg=(sum(r['pf'] for r in po) / len(po) / lppg[s['y']]) if po else None, npo=len(po))
def prank(vals, v):   # 0..1, ties share the middle
    below = sum(1 for x in vals if x < v); same = sum(1 for x in vals if x == v)
    return (below + (same - 1) / 2) / (len(vals) - 1)
dn = [k for k in X if X[k]['done']]
for k, x in X.items():
    allp = {m: prank([X[j][m] for j in X], x[m]) for m in ('ap', 'ppg', 'pct', 'diff', 'late')}
    x['reg'] = 100 * (.30 * allp['ap'] + .25 * allp['ppg'] + .30 * allp['pct'] + .08 * allp['diff'] + .07 * allp['late'])
    if not x['done']: x['score'] = None; continue
    dp = {m: prank([X[j][m] for j in dn], x[m]) for m in ('ap', 'ppg', 'pct', 'diff', 'late')}
    pp = prank([X[j]['poppg'] for j in dn if X[j]['poppg'] is not None], x['poppg']) if x['poppg'] is not None else 0
    x['score'] = 100 * (.18 * dp['ap'] + .14 * dp['ppg'] + .12 * dp['pct'] + .04 * dp['diff'] + .04 * dp['late'] + .40 * [0, .1, .25, .4, .55, 1][x['band']] + .08 * pp)
jx = {(r[0], r[1]): r for r in J['seasonX']}
for k, x in X.items():
    r = jx[k]
    eq(f'score {k}', r[2], x['score']); eq(f'regScore {k}', r[3], x['reg']); eq(f'poLuck {k}', r[4], x['pl']); eq(f'luckAll {k}', r[5], x['la'])
    eq(f'band {k}', r[6], x['band']); eq(f'early {k}', r[7], x['early3']); eq(f'late {k}', r[8], x['late3']); eq(f'luckyWins {k}', r[9], x['lw']); eq(f'unluckyLosses {k}', r[10], x['ul'])
    # band must agree with the finish rule: champion 1, runner-up 2
    if x['band'] == 5: eq(f'band champ {k}', x['s']['fin'], 1)
    if x['band'] == 4: eq(f'band ru {k}', x['s']['fin'], 2)
# ties are broken by year then owner id in the engine; compare the value sequence and membership above the cut
def chk_list(name, keys, f, n, rev=True):
    js = [tuple(r) for r in J['rankings'][name]]
    want = sorted(keys, key=lambda k: -f(k) if rev else f(k))
    eq(f'rank len {name}', len(js), min(n, len(want)))
    eq(f'rank values {name}', [f(k) for k in js], [f(k) for k in want[:n]])
    cut = f(want[n - 1]) if len(want) >= n else None
    for k in want[:n]:
        if cut is None or f(k) != cut: eq(f'rank member {name} {k}', k in js, True)
allk = list(X)
chk_list('best', dn, lambda k: X[k]['score'], 25)
chk_list('bestReg', allk, lambda k: X[k]['reg'], 25)
chk_list('luckyReg', allk, lambda k: luck[k], 25); chk_list('unluckyReg', allk, lambda k: luck[k], 25, False)
chk_list('luckyAll', dn, lambda k: X[k]['la'], 25); chk_list('unluckyAll', dn, lambda k: X[k]['la'], 25, False)
chk_list('bestChamps', [k for k in dn if X[k]['champ']], lambda k: X[k]['score'], 10)
chk_list('bestNonChamps', [k for k in dn if not X[k]['champ']], lambda k: X[k]['score'], 10)
chk_list('luckyRuns', [k for k in dn if X[k]['npo']], lambda k: X[k]['pl'], 10)
chk_list('unluckyExits', [k for k in dn if X[k]['exit']], lambda k: X[k]['pl'], 10, False)
eq('champ count in bestChamps pool', len([k for k in dn if X[k]['champ']]), len({s['y'] for s in done}))

# every title run ranked: percentiles among champions only
ch = [k for k in dn if X[k]['champ']]
def pmargin(k):
    po = [r for r in rows if (r['y'], r['o']) == k and r['t'] == 'po']
    return sum(r['pf'] - r['pa'] for r in po) / len(po) / lppg[k[0]]
TV = {'ap': lambda k: X[k]['ap'], 'ppg': lambda k: X[k]['ppg'], 'pct': lambda k: X[k]['pct'], 'diff': lambda k: X[k]['diff'], 'late': lambda k: X[k]['late'],
      'poPpg': lambda k: X[k]['poppg'], 'poMargin': pmargin, 'earned': lambda k: -X[k]['pl'] / X[k]['npo'], 'seed': lambda k: -X[k]['s']['seed']}
TWt = {'ap': .18, 'ppg': .14, 'pct': .10, 'diff': .05, 'late': .05, 'poPpg': .16, 'poMargin': .16, 'earned': .10, 'seed': .06}
eq('title weights sum', sum(TWt.values()), 1)
tsc = {k: 100 * sum(w * prank([TV[m](j) for j in ch], TV[m](k)) for m, w in TWt.items()) for k in ch}
jt = J['titleRank']
eq('title list covers every champion', sorted((r[0], r[1]) for r in jt), sorted(ch))
for r in jt: eq(f'titleScore {r[0]} {r[1]}', r[2], tsc[(r[0], r[1])])
eq('title list order', [r[2] for r in jt], sorted(tsc.values(), reverse=True))

# Elo: regular season and playoffs in order (playoff rounds after week 14), K 24, a quarter back to 1500 each new season
order = sorted([g for g in games if g['t'] != 'cons'], key=lambda g: (g['y'], g['w'] if g['t'] == 'reg' else 20 + g['w']))
R = {o: 1500.0 for o in owners}; hist = collections.defaultdict(list); cur = None
for g in order:
    if g['y'] != cur: cur = g['y']; R = {o: 1500 + .75 * (v - 1500) for o, v in R.items()}
    a, b = g['wo'], g['lo']
    if g['ws'] == g['ls'] and g['t'] == 'po':   # tied playoff game: whoever advanced won it
        if advanced(g, b) and not advanced(g, a): a, b = b, a
        res = 1
    else: res = .5 if g['ws'] == g['ls'] else 1
    ea = 1 / (1 + 10 ** ((R[b] - R[a]) / 400))
    R[a], R[b] = R[a] + 24 * (res - ea), R[b] + 24 * ((1 - res) - (1 - ea))
    hist[a].append((g['y'], R[a])); hist[b].append((g['y'], R[b]))
je = {r[0]: r for r in J['elo']}
for o in owners:
    h = hist[o]; pk = max(h, key=lambda x: x[1])
    eq(f'elo now {o}', je[o][1], h[-1][1], 1e-3); eq(f'elo peak {o}', je[o][2], pk[1], 1e-3)
    ends = []
    for y in years:
        e = [x for x in h if x[0] == y]
        if e: ends.append([y, e[-1][1]])
    eq(f'elo ends {o}', je[o][4], ends, 1e-3)
eq('elo is zero-sum', sum(R.values()) - 1500 * len(R), 0, 1e-6)


# ---------------- live playoff odds: every possible bracket outcome enumerated ----------------
import itertools
live_y = max((s['y'] for s in seasons if s['fin'] is None), default=None)
if J['odds'] is None: eq('odds only when no 10-team live bracket', live_y is None or sum(1 for s in seasons if s['y'] == live_y and s.get('clinch') in ('bye', 'po')) != 10, True)
else:
    ls = [s for s in seasons if s['y'] == live_y]; sd_of = {s['seed']: s['o'] for s in ls}
    mu, sdv = {}, {}
    for s in ls:
        v = [r['pf'] for r in reg if r['y'] == live_y and r['o'] == s['o']]
        mu[s['o']] = statistics.mean(v); sdv[s['o']] = statistics.stdev(v)
    def pw(a, b): return 0.5 * (1 + math.erf((mu[a] - mu[b]) / math.sqrt(sdv[a] ** 2 + sdv[b] ** 2) / math.sqrt(2)))
    played = [g for g in games if g['y'] == live_y and g['t'] == 'po']
    def prob(a, b, wk):   # chance a beats b in round wk, or the real result once played
        for g in played:
            if g['w'] == wk and {g['wo'], g['lo']} == {a, b}:
                if g['ws'] == g['ls']: return 1.0 if advanced(g, a) else 0.0
                return 1.0 if g['wo'] == a else 0.0
        return pw(a, b)
    reachN = collections.defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])   # qf, sf, final, title
    for bits in itertools.product((0, 1), repeat=9):
        it = iter(bits)
        def game(a, b, wk):
            x = next(it); w, l = (a, b) if x == 0 else (b, a)
            return w, prob(w, l, wk)
        pr = 1.0
        w1, q = game(sd_of[7], sd_of[10], 1); pr *= q
        w2, q = game(sd_of[8], sd_of[9], 1); pr *= q
        a1, q = game(sd_of[1], w2, 2); pr *= q
        a2, q = game(sd_of[2], w1, 2); pr *= q
        a3, q = game(sd_of[3], sd_of[6], 2); pr *= q
        a4, q = game(sd_of[4], sd_of[5], 2); pr *= q
        b1, q = game(a1, a4, 3); pr *= q
        b2, q = game(a2, a3, 3); pr *= q
        ch_, q = game(b1, b2, 4); pr *= q
        if pr == 0: continue
        for o in [sd_of[k] for k in range(1, 7)] + [w1, w2]: reachN[o][0] += pr
        for o in (a1, a2, a3, a4): reachN[o][1] += pr
        for o in (b1, b2): reachN[o][2] += pr
        reachN[ch_][3] += pr
    jo = {r[0]: r for r in J['odds']}
    eq('odds teams', sorted(jo), sorted(sd_of[k] for k in range(1, 11)))
    for o, r in jo.items():
        eq(f'odds {o}', r[2:], reachN[o], 1e-6)
    eq('title odds sum to 1', sum(r[5] for r in J['odds']), 1, 1e-6)

# ---------------- playoff streaks, droughts ----------------
def made(s):
    return any(r['y'] == s['y'] and r['o'] == s['o'] and r['t'] == 'po' for r in rows) or s.get('clinch') in ('bye', 'po')
po_runs, miss_runs = [], []
active = {s['o'] for s in seasons if s['y'] == years[-1]}
for o in owners:
    ys = sorted(s['y'] for s in seasons if s['o'] == o); last = ys[-1]
    for test, out, pool in ((lambda s: made(s), po_runs, ys), (lambda s: not made(s), miss_runs, [y for y in ys if S[(y, o)]['fin'] is not None or S[(y, o)].get('clinch') == 'out'])):
        run = None; prev = None
        for y in pool:
            ok = test(S[(y, o)])
            if ok and run and prev == y - 1: run[1] = y
            elif ok: run = [y, y]; out.append((o, run))
            else: run = None
            prev = y
def norm(lst):
    return sorted([[o, r[1] - r[0] + 1, r[0], r[1], r[1] == max(s['y'] for s in seasons if s['o'] == o) and o in active] for o, r in lst], key=lambda x: (-x[1], -x[3]))
for nm, mine in (('poStreaks', norm(po_runs)), ('missStreaks', norm(miss_runs))):
    js = J[nm]
    eq(f'{nm} count', len(js), len(mine)); eq(f'{nm} lengths', [x[1] for x in js], [x[1] for x in mine])
    eq(f'{nm} set', sorted(map(tuple, js)), sorted(map(tuple, mine)))
dr = []
for o in sorted(active):
    t = [s['y'] for s in seasons if s['o'] == o and s['fin'] == 1]
    dr.append([o, sum(1 for s in seasons if s['o'] == o and s['fin'] is not None and (not t or s['y'] > max(t))), max(t) if t else None])
eq('droughts', sorted(map(tuple, J['droughts'])), sorted(map(tuple, dr)))
eq('droughts order', [x[1] for x in J['droughts']], sorted([x[1] for x in dr], reverse=True))

# ---------------- time machine: every champion vs every champion ----------------
ravg = statistics.mean(r['pf'] for r in reg)
def era(y, o): return [r['pf'] * ravg / lppg[y] for r in reg if r['y'] == y and r['o'] == o]
for ya, oa, yb, ob, p in J['tm']:
    A, B = era(ya, oa), era(yb, ob)
    w = sum(1 for x in A for z in B if x > z + 1e-9); t = sum(1 for x in A for z in B if abs(x - z) <= 1e-9)
    eq(f'time machine {ya} {oa} vs {yb} {ob}', p, (w + t / 2) / (len(A) * len(B)), 1e-6)

# ---------------- Legacy Score ----------------
pfmax = {y: max(s['PF'] for s in seasons if s['y'] == y) for y in years}
leg = {}
for o in owners:
    ds = [s for s in seasons if s['o'] == o and s['fin'] is not None]
    if not ds: continue
    v = 0
    for s in ds:
        k = (s['y'], o)
        v += [0, 1, 2, 3.5, 6, 18][X[k]['band']] + (1.5 if s['seed'] == 1 else 0) + (1.5 if s['PF'] == pfmax[s['y']] else 0) + 8 * (X[k]['ap'] - .5)
    leg[o] = (v, len(ds))
eq('legacy members', sorted(r[0] for r in J['legacy']), sorted(leg))
for r in J['legacy']: eq(f'legacy {r[0]}', r[1:], list(leg[r[0]]))
eq('legacy order', [r[1] for r in J['legacy']], sorted([v[0] for v in leg.values()], reverse=True))

# ---------------- rivalries ranked ----------------
pr = collections.defaultdict(list)
for r in rows:
    if r['t'] in ('reg', 'po') and r['o'] < r['opp']: pr[(r['o'], r['opp'])].append(r)
el = {k: v for k, v in pr.items() if len(v) >= 10}
def rstats(v):
    W = sum(r['res'] == 'W' for r in v); L = sum(r['res'] == 'L' for r in v)
    return dict(G=len(v), even=1 - abs(W - L) / len(v), po=sum(r['t'] == 'po' for r in v), close=sum(abs(r['pf'] - r['pa']) <= 10 for r in v) / len(v))
RS = {k: rstats(v) for k, v in el.items()}
rsc = {k: 100 * sum(w * prank([RS[j][m] for j in RS], RS[k][m]) for m, w in (('G', .35), ('even', .25), ('po', .20), ('close', .20))) for k in RS}
def series_run(v):
    v = sorted(v, key=lambda r: (r['y'], r['w'] if r['t'] == 'reg' else 20 + r['w'])); best = 0; cur = 0; who = None
    for r in v:
        if r['res'] == 'T': cur = 0; who = None; continue
        if r['res'] == who: cur += 1
        else: who = r['res']; cur = 1
        best = max(best, cur)
    return best
jr = {tuple(sorted((r[0], r[1]))): r for r in J['rivalries']}
eq('rivalry pairs', sorted(jr), sorted(el))
for k in el:
    r = jr[k]; eq(f'rivalry score {k}', r[2], rsc[k]); eq(f'rivalry run {k}', r[3], series_run(el[k])); eq(f'rivalry close {k}', r[5], RS[k]['close'])
eq('rivalry order', [r[2] for r in J['rivalries']], sorted(rsc.values(), reverse=True))

# ---------------- FFPI: all-time all-play, brute force (every score against every other score) ----------------
ff_reg = [(r, round(r['pf'] * ravg / lppg[r['y']], 6)) for r in reg]
ff_all = ff_reg + [(r, round(r['pf'] * ravg / lppg[r['y']], 6)) for r in rows if r['t'] == 'po']
def brute(pool):
    vals = [v for _, v in pool]; n = len(vals); out = {}
    srt = sorted(vals)
    import bisect
    for i, (r, v) in enumerate(pool):
        # counted with bisect on a sorted copy, then spot-checked by a full scan below
        lt = bisect.bisect_left(srt, v); eqn = bisect.bisect_right(srt, v) - lt - 1
        out[i] = (lt, eqn, n - 1 - lt - eqn)
    for i in range(0, n, 97):   # full scan on every 97th score
        v = pool[i][1]; lt = sum(1 for x in vals if x < v); eqn = sum(1 for x in vals if x == v) - 1
        assert out[i] == (lt, eqn, n - 1 - lt - eqn)
    return out
BR, BA = brute(ff_reg), brute(ff_all)
nR, nA = len(ff_reg) - 1, len(ff_all) - 1
pr_reg = {i: (w + t / 2) / nR for i, (w, t, l) in BR.items()}; pr_all = {i: (w + t / 2) / nA for i, (w, t, l) in BA.items()}
jc2 = {r[0]: r for r in J['ffCareer']}
for o in owners:
    ir = [i for i, (r, v) in enumerate(ff_reg) if r['o'] == o]; ia = [i for i, (r, v) in enumerate(ff_all) if r['o'] == o]
    ipo = [i for i in ia if ff_all[i][0]['t'] == 'po']
    eq(f'ffpi {o}', jc2[o][1], 100 * statistics.mean(pr_reg[i] for i in ir))
    eq(f'ffpiAll {o}', jc2[o][2], 100 * statistics.mean(pr_all[i] for i in ia))
    eq(f'ffpiPO {o}', jc2[o][3], 100 * statistics.mean(pr_all[i] for i in ipo) if ipo else None)
    eq(f'ffRec {o}', jc2[o][4], [sum(BR[i][0] for i in ir), sum(BR[i][2] for i in ir), sum(BR[i][1] for i in ir)])
    eq(f'ffXW {o}', jc2[o][5], sum(pr_reg[i] for i in ir))
for y_, o_, f1_, f2_ in J['ffSeason']:
    ir = [i for i, (r, v) in enumerate(ff_reg) if r['o'] == o_ and r['y'] == y_]; ia = [i for i, (r, v) in enumerate(ff_all) if r['o'] == o_ and r['y'] == y_]
    eq(f'ffpi season {y_} {o_}', [f1_, f2_], [100 * statistics.mean(pr_reg[i] for i in ir), 100 * statistics.mean(pr_all[i] for i in ia)])
eq('ffpi best weeks', [r[3] * ravg / lppg[r[0]] for r in J['ffBest']], sorted((v for _, v in ff_reg), reverse=True)[:25], 1e-5)
# weekly all-play counts add up to each season's all-play record
apg = collections.defaultdict(lambda: [0, 0, 0])
for y_, w_, o_, a1, a2, a3 in J['apWeeks']:
    lst = week[(y_, w_)]; me = [r for r in lst if r['o'] == o_][0]
    eq(f'week all-play {y_} {w_} {o_}', [a1, a2, a3], [sum(me['pf'] > x['pf'] for x in lst), sum(me['pf'] < x['pf'] for x in lst), sum(me['pf'] == x['pf'] for x in lst) - 1])

# ---------------- superlatives: each holder must be the unique #1 under the stated rule ----------------
def wlt(rs): return [sum(r['res'] == 'W' for r in rs), sum(r['res'] == 'L' for r in rs), sum(r['res'] == 'T' for r in rs)]
def pctr(rs):
    w, l, t = wlt(rs); return (w + t / 2) / (w + l + t) if w + l + t else None
nseas = {o: len([s for s in seasons if s['o'] == o]) for o in owners}
SP = {}
for o in owners:
    ss = sorted([s for s in seasons if s['o'] == o], key=lambda s: s['y'])
    R_ = [r for r in reg if r['o'] == o]
    W = sum(s['W'] for s in ss); L = sum(s['L'] for s in ss); T = sum(s['T'] for s in ss)
    e_, m_, l_ = pctr([r for r in R_ if r['w'] <= 4]), pctr([r for r in R_ if 5 <= r['w'] <= 9]), pctr([r for r in R_ if r['w'] >= 10])
    adj = [r['pf'] * ravg / lppg[r['y']] for r in R_]
    po = [r for r in rows if r['o'] == o and r['t'] == 'po']; pw, pl, pt = wlt(po)
    nfin = sum(1 for g in finals if o in (g['wo'], g['lo'])); ntit = sum(1 for s in ss if s['fin'] == 1)
    cl = [r for r in rows if r['o'] == o and r['t'] != 'cons' and abs(r['pf'] - r['pa']) < 5]
    semis = [s for s in ss if s['fin'] is not None and s['fin'] <= 4]
    runs = [r[1] - r[0] + 1 for oo, r in po_runs if oo == o]
    last = ss[-1]
    SP[o] = dict(n=len(ss), pct=(W + T / 2) / (W + L + T), fade=e_ - l_, late=l_, gap=max(e_, m_, l_) - min(e_, m_, l_),
        cv=statistics.stdev(adj) / statistics.mean(adj), rng=max(r['pf'] for r in R_) - min(r['pf'] for r in R_),
        hiAll=max(r['pf'] for r in rows if r['o'] == o and r['t'] != 'cons'), tie=T / (W + L + T), finals=nfin, titles=ntit,
        poG=pw + pl + pt, poPct=(pw + pt / 2) / (pw + pl + pt) if po else None,
        poApps=len({r['y'] for r in po} | {s['y'] for s in ss if s.get('clinch') in ('bye', 'po')}),
        streak=max(runs) if runs else 0, closeG=len(cl), closePct=pctr(cl),
        luck=sum(luck[(s['y'], o)] for s in ss), ffpi=100 * statistics.mean(pr_reg[i] for i, (r, v) in enumerate(ff_reg) if r['o'] == o),
        semiSeed=max((s['seed'] for s in semis), default=None),
        mic=last['y'] if (o not in active and last['fin'] == 1) else None,
        debut=ss[0]['y'] if (ss[0]['y'] > years[0] and ss[0]['fin'] == 1) else None)
RULES = {
    'resume': (lambda x: True, lambda x: x['pct']), 'september': (lambda x: x['n'] >= 2, lambda x: x['fade']),
    'december': (lambda x: x['n'] >= 2, lambda x: x['late']), 'bridesmaid': (lambda x: x['titles'] == 0 and x['finals'] > 0, lambda x: x['finals']),
    'bigone': (lambda x: True, lambda x: x['hiAll']), 'biggame': (lambda x: x['poG'] >= 5, lambda x: x['poPct']),
    'invited': (lambda x: x['finals'] == 0, lambda x: x['poApps']), 'ties': (lambda x: x['n'] >= 2, lambda x: x['tie']),
    'january': (lambda x: True, lambda x: (x['finals'], sum(1 for r in rows if r['t'] == 'po' and r['res'] == 'W' and r['o'] == x['o']))),
    'cruise': (lambda x: x['n'] >= 5, lambda x: -x['gap']), 'cinderella': (lambda x: x['semiSeed'] is not None, lambda x: x['semiSeed']),
    'micdrop': (lambda x: x['mic'] is not None, lambda x: x['mic']), 'oneanddone': (lambda x: x['poG'] >= 10, lambda x: -x['poPct']),
    'boombust': (lambda x: x['n'] >= 5, lambda x: x['cv']), 'steady': (lambda x: x['n'] >= 3, lambda x: -x['rng']),
    'streak': (lambda x: True, lambda x: x['streak']), 'goneTooSoon': (lambda x: x['n'] <= 3, lambda x: x['ffpi']),
    'rookie': (lambda x: x['debut'] is not None, lambda x: -x['debut']), 'horseshoe': (lambda x: True, lambda x: x['luck']),
    'icewater': (lambda x: x['closeG'] >= 10, lambda x: x['closePct']), 'regking': (lambda x: x['n'] >= 2, lambda x: x['pct']),
    'snakebit': (lambda x: x['n'] >= 2, lambda x: -x['luck'] / x['n']),
}
for o in SP: SP[o]['o'] = o
js_sup = {x[0]: x for x in J['sup']}
eq('superlative categories', sorted(js_sup), sorted(RULES))
held = collections.Counter()
for k, (ok, val) in RULES.items():
    pool = [(val(SP[o]), o) for o in owners if ok(SP[o])]
    top = max(v for v, o in pool)
    hold = sorted(o for v, o in pool if v == top or (not isinstance(v, tuple) and abs(v - top) < 1e-9))
    eq(f'sup holders {k}', sorted(js_sup[k][1]), hold)
    eq(f'sup pool size {k}', js_sup[k][4], len(pool))
    if not isinstance(top, tuple): eq(f'sup value {k}', js_sup[k][2], top, 1e-6)
    for o in hold: held[o] += 1
eq('every manager holds a superlative', sorted(o for o in owners if held[o] == 0), [])

# ---------------- Arcade: every puzzle fact re-derived from the clean data ----------------
import datetime as _dt
A_ = J['arc']; NK = C['nick']
nk_ = lambda o: NK[o]
regwk = {y: max(r['w'] for r in reg if r['y'] == y) for y in years}
def wk1(y):
    d = _dt.date(y, 9, 1)
    while d.weekday() != 0: d += _dt.timedelta(days=1)
    return d + _dt.timedelta(days=6)
def ldate(y, t, w): return (wk1(y) + _dt.timedelta(days=7 * ((w if t == 'reg' else regwk[y] + w) - 1))).isoformat()
seasons_by_y = collections.defaultdict(list)
for s_ in seasons: seasons_by_y[s_['y']].append(s_)
first_y = {o: min(s_['y'] for s_ in seasons if s_['o'] == o) for o in owners}
import re as _re
kinds = collections.Counter()
for e in A_['events']:
    kinds[e['kind']] += 1; y_, f_ = e['y'], e['fact']
    eq(f"event date {e['kind']} {y_} {e['wk']}", e['date'], ldate(y_, e['type'], e['wk']))
    eq(f"event text has no year {e['text']}", bool(_re.search(r'(19|20)\d\d', e['text'])), False)
    k = e['kind']
    if k == 'title':
        g = [g for g in finals if g['y'] == y_][0]
        eq(f'event title {y_}', [f_['o'], f_['ws'], f_['ls']], [g['wo'], g['ws'], g['ls']]); eq(f'event title fin {y_}', S[(y_, f_['o'])]['fin'], 1)
        assert nk_(g['wo']) in e['text'] and nk_(g['lo']) in e['text'] and S[(y_, g['wo'])]['team'] in e['text']
    elif k == 'last':
        s_ = S[(y_, f_['o'])]; eq(f'event last {y_}', s_['fin'], s_['n']); eq(f'event last wk {y_}', e['wk'], regwk[y_])
        assert f"{s_['W']}-{s_['L']}" in e['text']
    elif k == 'seed1':
        eq(f'event seed1 {y_}', S[(y_, f_['o'])]['seed'], 1); eq(f'event seed1 wk {y_}', e['wk'], regwk[y_])
    elif k in ('high', 'low'):
        yr = [r for r in reg if r['y'] == y_]; v = (max if k == 'high' else min)(r['pf'] for r in yr)
        hit = [r for r in yr if r['pf'] == v]
        eq(f'event {k} {y_}', [len(hit), hit[0]['o'], hit[0]['w'], v], [1, f_['o'], e['wk'], f_['pf']])
    elif k == 'blowout':
        yg = [g for g in games if g['y'] == y_ and g['t'] == 'reg']; m = max(g['ws'] - g['ls'] for g in yg); hit = [g for g in yg if g['ws'] - g['ls'] == m]
        eq(f'event blowout {y_}', [len(hit), hit[0]['wo'], hit[0]['w'], m], [1, f_['w'], e['wk'], f_['margin']])
    elif k == 'debut':
        eq(f'event debut {y_}', [first_y[f_['o']], e['wk']], [y_, 1]); assert y_ > years[0]
    elif k == 'name':
        r1 = [g for g in games if g['y'] == y_ and g['t'] == 'reg' and g['w'] == 1 and f_['o'] in (g['wo'], g['lo'])][0]
        eq(f'event name {y_} {f_["o"]}', f_['team'], r1['wt'] if r1['wo'] == f_['o'] else r1['lt'])
    elif k == 'tie':
        hit = [r for r in reg if r['y'] == y_ and r['w'] == e['wk'] and r['res'] == 'T' and r['o'] == f_['a'] and r['opp'] == f_['b']]
        eq(f'event tie {y_} {e["wk"]}', [len(hit), hit[0]['pf'] if hit else None], [1, f_['s']])
    elif k == 'streak':
        eq('event streak', [f_['o'], f_['len']], [J['streakWin'][0][0], J['streakWin'][0][1]]); assert J['streakWin'][1][1] < f_['len']
    elif k == 'record':
        # this score beat every earlier non-consolation score
        key = lambda g: (ldate(g['y'], g['t'], g['w']),)
        mine = [g for g in games if g['t'] != 'cons' and g['y'] == y_ and g['t'] == e['type'] and g['w'] == e['wk'] and g['wo'] == f_['o'] and g['ws'] == f_['pf']]
        prior = [max(g['ws'], g['ls']) for g in games if g['t'] != 'cons' and ldate(g['y'], g['t'], g['w']) < e['date']]
        eq(f'event record {y_} {e["wk"]}', [len(mine), f_['pf'] > max(prior), f_['prev'] == max(prior)], [1, True, True])
        eq(f'event record same week {y_}', max(max(g['ws'], g['ls']) for g in games if g['t'] != 'cons' and ldate(g['y'], g['t'], g['w']) == e['date']), f_['pf'])
    elif k == 'upset':
        top = [s_ for s_ in seasons if s_['y'] == y_ and s_['seed'] == 1][0]
        pg = sorted([g for g in games if g['y'] == y_ and g['t'] == 'po' and top['o'] in (g['wo'], g['lo'])], key=lambda g: g['w'])[0]
        eq(f'event upset {y_}', [pg['lo'], pg['wo'], pg['w']], [top['o'], f_['w'], e['wk']]); eq(f'event upset o {y_}', f_['o'], top['o'])
    else: fails.append(('unknown event kind', k, None))
# expected counts: one title and last per completed season, one #1 seed per season, every team name
eq('events titles', kinds['title'], len({s_['y'] for s_ in done})); eq('events lasts', kinds['last'], len({s_['y'] for s_ in done})); eq('events seed1', kinds['seed1'], len(years))
eq('events debuts', kinds['debut'], len([o for o in owners if first_y[o] > years[0]]))
eq('events ties', kinds['tie'], sum(1 for r in reg if r['res'] == 'T') // 2)
nfl_dates = [_dt.date.fromisoformat(d) for d, t in A_['nfl']]
eq('nfl events in order', nfl_dates, sorted(nfl_dates))
for cards in A_['timelines']:
    ds = [_dt.date.fromisoformat(c[2]) for c in cards]
    eq('timeline size', len(cards), 9); eq('timeline distinct', len({c[3] for c in cards}), 9)
    eq('timeline spacing', min(abs((a - b).days) for i, a in enumerate(ds) for b in ds[i + 1:]) >= 45, True)
    eq('timeline mix', [sum(c[0] == 'nfl' for c in cards) >= 2, sum(c[0] == 'affl' for c in cards) >= 4], [True, True])
    eq('timeline caps', max(collections.Counter(c[1] for c in cards if c[0] == 'affl' and c[1] != 'title').values()), 1)
# Deep Dive: rebuild every prompt's answer set and depth
nfin = {o: sum(1 for g in finals if o in (g['wo'], g['lo'])) for o in owners}
def made2(s_): return made(s_)
cnt = lambda it: collections.Counter(it)
def deep_truth(t):
    i, p_ = t['id'], t['p']
    if i == 'title': return cnt(s_['o'] for s_ in done if s_['fin'] == 1)
    if i == 'last': return cnt(s_['o'] for s_ in done if s_['fin'] == s_['n'])
    if i == 'final': return {o: nfin[o] for o in owners if nfin[o]}
    if i == 'seed1': return cnt(s_['o'] for s_ in seasons if s_['seed'] == 1)
    if i == 'pfc': return cnt(s_['o'] for s_ in seasons if s_['PF'] == max(x['PF'] for x in seasons if x['y'] == s_['y']))
    if i == 'hi': return cnt(r['o'] for r in reg if r['pf'] >= p_)
    if i == 'lo': return cnt(r['o'] for r in reg if r['pf'] < p_)
    if i == 'hiloss': return cnt(r['o'] for r in rows if r['t'] != 'cons' and r['res'] == 'L' and r['pf'] >= p_)
    if i == 'lowin': return cnt(r['o'] for r in rows if r['t'] != 'cons' and r['res'] == 'W' and r['pf'] < p_)
    if i == 'tie': return {o: SP[o]['tie'] * sum(s_['W'] + s_['L'] + s_['T'] for s_ in seasons if s_['o'] == o) for o in owners if SP[o]['tie'] > 0}
    if i == 'tenw': return cnt(s_['o'] for s_ in seasons if s_['W'] >= 10)
    if i == 'played': return {s_['o']: nseas[s_['o']] for s_ in seasons if s_['y'] == p_}
    if i == 'madepo': return {s_['o']: SP[s_['o']]['poApps'] for s_ in seasons if s_['y'] == p_ and made(s_)}
    if i == 'beatpo': return cnt(r['o'] for r in rows if r['t'] == 'po' and r['res'] == 'W' and r['opp'] == p_)
    if i == 'yseed1champ': return {s_['y']: 1 for s_ in done if s_['fin'] == 1 and s_['seed'] == 1}
    if i == 'ylowchamp': return {s_['y']: 1 for s_ in done if s_['fin'] == 1 and s_['seed'] >= 5}
    if i == 'ytop3': return {s_['y']: 4 - s_['fin'] for s_ in done if s_['o'] == p_ and s_['fin'] <= 3}
    if i == 'ymiss': return {s_['y']: 1 for s_ in seasons if s_['o'] == p_ and not made(s_) and (s_['fin'] is not None or s_.get('clinch') == 'out')}
    raise Exception(i)
for t in A_['deep']:
    tr = deep_truth(t); n = len(tr)
    order = sorted(tr.items(), key=lambda kv: (-kv[1], str(kv[0])))
    want = []
    for k_, c_ in order:
        above = sum(1 for v in tr.values() if v > c_); same = sum(1 for v in tr.values() if v == c_)
        want.append([k_, round(c_, 6), 1000 if n == 1 else round(300 + 700 * (above + (same - 1) / 2) / (n - 1) + 1e-9)])
    got = sorted([[a[0], round(a[1], 6), a[2]] for a in t['answers']], key=lambda x: str(x[0])); want = sorted(want, key=lambda x: str(x[0]))
    eq(f"deep {t['q']}", got, want)
for dd in A_['dailyDeep']: eq('deep daily size', [len(dd), len(set(dd))], [7, 7])
# Season fingerprint
for y_, o_, sc_, W_, L_, T_, avg_, opts_ in A_['finger']:
    rs = sorted([r for r in reg if r['y'] == y_ and r['o'] == o_], key=lambda r: r['w'])
    eq(f'finger {y_} {o_}', [sc_, [W_, L_, T_], avg_], [[r['pf'] for r in rs], wlt(rs), round(statistics.mean(r['pf'] for r in rs), 6)])
    eq(f'finger opts {y_} {o_}', [o_ in opts_, len(set(opts_)), all((y_, x) in S for x in opts_)], [True, 4, True])
# Time machine windows
apw_ = {}
for k_, lst in week.items():
    for r in lst: apw_[(r['y'], r['w'], r['o'])] = (sum(r['pf'] > x['pf'] for x in lst) + 0.5 * (sum(r['pf'] == x['pf'] for x in lst) - 1)) / (len(lst) - 1)
for y1, w1, y2, w2, k_, ans, table, opts_ in A_['windows']:
    rs = [r for r in reg if (y1, w1) <= (r['y'], r['w']) <= (y2, w2)]
    st = {}
    for o in {r['o'] for r in rs}:
        x = [r for r in rs if r['o'] == o]; w, l, t = wlt(x)
        if len(x) < 20: continue
        st[o] = {'G': len(x), 'W': w, 'L': l, 'T': t, 'avg': statistics.mean(r['pf'] for r in x), 'pct': (w + t / 2) / len(x), 'wins': w + t / 2, 'luck': w + t / 2 - sum(apw_[(r['y'], r['w'], o)] for r in x)}
    best = max(st.values(), key=lambda v: v[k_])
    top = [o for o in st if st[o][k_] == best[k_]]
    eq(f'window {y1}/{w1}-{y2}/{w2} {k_}', [ans, len(top)], [top[0], 1])
    eq(f'window table {y1}/{w1}', sorted([row[0], row[1], row[2], row[3], row[4], round(row[5], 4)] for row in table), sorted([o, v['G'], v['W'], v['L'], v['T'], round(v[k_], 4)] for o, v in st.items()))
    eq(f'window opts {y1}/{w1}', [ans in opts_, len(set(opts_)), all(x in st for x in opts_)], [True, 4, True])
# Higher or lower
def hlv(k_, y_, o_):
    s_ = S[(y_, o_)]
    if k_ == 'PF': return s_['PF']
    if k_ == 'W': return s_['W']
    if k_ == 'ap': a = ap[(y_, o_)]; return round((a[0] + a[2] / 2) / (a[0] + a[1] + a[2]), 3)
    if k_ == 'hi': return max(r['pf'] for r in reg if r['y'] == y_ and r['o'] == o_)
for k_, ya, oa, va, yb, ob, vb in A_['hl']:
    eq(f'hl {k_} {ya} {oa}', [va, vb], [hlv(k_, ya, oa), hlv(k_, yb, ob)]); eq('hl differs', va != vb, True)
# Who am I
for o_, ny, clues in A_['who']:
    ss = sorted([s_ for s_ in seasons if s_['o'] == o_], key=lambda s_: s_['y']); R_ = [r for r in reg if r['o'] == o_]
    hi_ = max(R_, key=lambda r: (r['pf'], -r['y'], -r['w']))
    W_ = sum(s_['W'] for s_ in ss); L_ = sum(s_['L'] for s_ in ss); T_ = sum(s_['T'] for s_ in ss)
    tit = [s_ for s_ in ss if s_['fin'] == 1]; lst = [s_ for s_ in ss if s_['fin'] == s_['n']]
    best = min(s_['fin'] for s_ in ss if s_['fin'] is not None)
    c1 = f"Played {len(ss)} seasons" + ('' if ss[0]['y'] == ss[-1]['y'] else f" between {ss[0]['y']} and {ss[-1]['y']}") + f", with {SP[o_]['poApps']} playoff trips."
    c2 = f"Career regular-season record: {W_}-{L_}" + (f"-{T_}" if T_ else '') + '.'
    c3 = (f"{len(tit)} title{'s' if len(tit) > 1 else ''}, {len(lst)} last-place finish{'' if len(lst) == 1 else 'es'}." if tit else f"No titles. Best finish: {best}{({1: 'st', 2: 'nd', 3: 'rd'}).get(best, 'th')}.")
    c4 = f"Career-high score: {int(hi_['pf'])}, in {hi_['y']} Week {hi_['w']}."
    team = [g for g in games if g['y'] == ny and o_ in (g['wo'], g['lo'])]
    eq(f'who clues {o_}', clues[:4], [c1, c2, c3, c4]); eq(f'who team {o_} {ny}', clues[4], f'In {ny} the team was called "{S[(ny, o_)]["team"]}".')
    eq(f'who n {o_}', len(ss) >= 3, True); eq(f'who high unique {o_}', sum(1 for r in R_ if r['pf'] == hi_['pf']), 1)
# League grid criteria and puzzles
lastY = years[-1]
CR = {'title': lambda o: SP[o]['titles'] > 0, 'notitle': lambda o: SP[o]['titles'] == 0, 'last': lambda o: any(s_['fin'] == s_['n'] for s_ in seasons if s_['o'] == o),
      'og': lambda o: first_y[o] == years[0], 'active': lambda o: o in active, 'ten': lambda o: nseas[o] >= 10,
      'h160': lambda o: any(r['pf'] >= 160 for r in rows if r['o'] == o and r['t'] != 'cons'), 'final': lambda o: nfin[o] > 0,
      'seed1': lambda o: any(s_['seed'] == 1 for s_ in seasons if s_['o'] == o), 'pfc': lambda o: any(s_['PF'] == max(x['PF'] for x in seasons if x['y'] == s_['y']) for s_ in seasons if s_['o'] == o),
      'win': lambda o: sum(s_['W'] for s_ in seasons if s_['o'] == o) > sum(s_['L'] for s_ in seasons if s_['o'] == o), 'tenw': lambda o: any(s_['W'] >= 10 for s_ in seasons if s_['o'] == o),
      'tie': lambda o: any(s_['T'] > 0 for s_ in seasons if s_['o'] == o), 'u50': lambda o: any(r['pf'] < 50 for r in rows if r['o'] == o and r['t'] != 'cons')}
for k_, f_ in CR.items(): eq(f'grid crit {k_}', A_['crit'][k_], sorted(o for o in owners if f_(o)))
def can_match(cells):
    m = {}
    def tryc(i, seen):
        for o in cells[i]:
            if o in seen: continue
            seen.add(o)
            if o not in m or tryc(m[o], seen): m[o] = i; return True
        return False
    return all(tryc(i, set()) for i in range(len(cells)))
for g_ in A_['grids']:
    eq('grid generated', g_ is not None, True)
    if not g_: continue
    rk, ck, cells = g_
    eq('grid six criteria', len(set(rk + ck)), 6)
    want = [sorted(o for o in owners if CR[a](o) and CR[b](o)) for a in rk for b in ck]
    eq(f'grid cells {rk} {ck}', [sorted(c) for c in cells], want); eq('grid solvable', can_match(want), True); eq('grid no empty cell', min(len(c) for c in want) > 0, True)

# ---------------- Win line: the score that should win (week median, season median, season average) ----------------
def lpct(w, l, t): return (w + t / 2) / (w + l + t) if w + l + t else None
yreg = {y: sorted(r['pf'] for r in reg if r['y'] == y) for y in years}
sline = {y: (statistics.median(yreg[y]), sum(yreg[y]) / len(yreg[y])) for y in years}
for y in years: eq(f'win line {y}', J['wl']['line'][str(y)], list(sline[y]), 1e-6)
wkmed = {k: statistics.median([r['pf'] for r in lst]) for k, lst in week.items()}
def line_of(r, d):
    if d == 'avg': return sline[r['y']][1]
    if d == 'med' or r['t'] != 'reg': return sline[r['y']][0]
    return wkmed[(r['y'], r['w'])]
def hit_of(r, d):
    L = line_of(r, d)
    return 1 if r['pf'] > L + 1e-9 else 0 if r['pf'] < L - 1e-9 else 0.5
def lstats(lst, d):
    out = [len(lst), 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    for r in lst:
        h = hit_of(r, d); ri = 'WLT'.index(r['res'])
        out[4 + ri] += 1
        if h == 1: out[1] += 1; out[7 + ri] += 1
        elif h == 0: out[3] += 1; out[10 + ri] += 1
        else: out[2] += 1
    return out
pools = {'reg': reg, 'all': [r for r in rows if r['t'] in ('reg', 'po')]}
for d in ('wk', 'med', 'avg'):
    for p, pl in pools.items():
        eq(f'win line league {d} {p}', J['wl']['league'][d][p], lstats(pl, d))
        for x in J['wl']['byO'][d][p]:
            mine = lstats([r for r in pl if r['o'] == x[0]], d)
            eq(f'win line {d} {p} {x[0]}', x[1:14], mine)
            eq(f'win line luck {d} {p} {x[0]}', x[14], mine[4] + mine[6] / 2 - (mine[1] + mine[2] / 2), 1e-6)
        for x in J['wl']['bySeason'][d][p]:
            eq(f'win line season {d} {p} {x[0]} {x[1]}', x[2:], lstats([r for r in pl if r['o'] == x[1] and r['y'] == x[0]], d))
    # line streaks: regular season, in order, a score on the line ends both kinds
    for x in J['wl']['streaks'][d]:
        lst = sorted([r for r in reg if r['o'] == x[0]], key=lambda r: (r['y'], r['w']))
        best = {1: None, 0: None}; cur = None
        for r in lst:
            h = hit_of(r, d)
            if h == 0.5: cur = None; continue
            if cur and cur[0] == h: cur[1] += 1
            else: cur = [h, 1, r['y'], r['w']]
            if best[h] is None or cur[1] > best[h][0]: best[h] = [cur[1], cur[2], cur[3]]
        eq(f'line streaks {d} {x[0]}', [x[1], x[2], x[3]], [best[1], best[0], [cur[0], cur[1]] if cur else None])
# sanity: a score over the week median wins far more often than one under it
L = J['wl']['league']['wk']['reg']; eq('over the line wins more', lpct(L[7], L[8], L[9]) > 0.7 > 0.3 > lpct(L[10], L[11], L[12]), True)

# ---------------- streaky: runs test and momentum ----------------
mom = [[0, 0, 0], [0, 0, 0]]
for x in J['streaky']:
    o = x[0]; lst = sorted([r for r in reg if r['o'] == o], key=lambda r: (r['y'], r['w']))
    seq = [r['res'] for r in lst if r['res'] != 'T']; n = len(seq); nW = seq.count('W'); nL = n - nW
    runs = sum(1 for i, v in enumerate(seq) if i == 0 or v != seq[i - 1])
    E = 1 + 2 * nW * nL / n; V = 2 * nW * nL * (2 * nW * nL - n) / (n * n * (n - 1))
    z = (runs - E) / math.sqrt(V) if V > 0 else None
    aW = [0, 0, 0]; aL = [0, 0, 0]
    for i, r in enumerate(lst):
        if i == 0: continue
        p = lst[i - 1]
        if p['y'] != r['y'] or p['res'] == 'T': continue
        (aW if p['res'] == 'W' else aL)['WLT'.index(r['res'])] += 1
        mom[0 if p['res'] == 'W' else 1]['WLT'.index(r['res'])] += 1
    mx = {'W': 0, 'L': 0}; cur = None
    for r in lst:
        if r['res'] == 'T': cur = None; continue
        cur = [r['res'], cur[1] + 1] if cur and cur[0] == r['res'] else [r['res'], 1]
        mx[r['res']] = max(mx[r['res']], cur[1])
    now = ['T', 1] if lst[-1]['res'] == 'T' else cur
    eq(f'streaky {o}', x[1:12], [n, nW, nL, runs, E, z, aW, aL, mx['W'], mx['L'], now], 1e-5)
eq('momentum', J['momentum'], mom)

# ---------------- consistency ----------------
for x in J['cons']:
    o = x[0]; v = []
    for (y, w), lst in week.items():
        avg = sum(r['pf'] for r in lst) / len(lst); v += [r['pf'] - avg for r in lst if r['o'] == o]
    sv = sorted(v); ss = sorted([s for s in seasons if s['o'] == o], key=lambda s: s['y'])
    app = [(ap[(s['y'], o)][0] + ap[(s['y'], o)][2] / 2) / sum(ap[(s['y'], o)][:3]) for s in ss]
    fins = [s['fin'] for s in ss if s['fin'] is not None]
    ppp = [s['PF'] / (s['W'] + s['L'] + s['T']) - lppg[s['y']] for s in ss]
    eq(f'consistency {o}', x[1:], [statistics.stdev(v), sv[int(len(v) * .1)], sv[int(len(v) * .9)], statistics.stdev(app) if len(ss) >= 3 else None,
        statistics.stdev(fins) if len(fins) >= 3 else None, statistics.stdev(ppp) if len(ss) >= 3 else None, sum(1 for a in app if a >= .5 - 1e-12), min(app), max(app)], 1e-5)

# ---------------- trends ----------------
TR = J['trends']
eq('trend ppg', TR['ppg'], [[y, lppg[y]] for y in years], 1e-6)
spct = lambda s: (s['W'] + s['T'] / 2) / (s['W'] + s['L'] + s['T'])
eq('trend parity', TR['parity'], [[y, statistics.stdev([spct(s) for s in seasons if s['y'] == y])] for y in years], 1e-6)
for y in years:
    gs = [g for g in games if g['y'] == y and g['t'] != 'cons']; mg = [round(g['ws'] - g['ls'], 1) for g in gs]
    eq(f'trend margin {y}', [x for x in TR['margin'] if x[0] == y][0][1:], [len(gs), sum(mg) / len(gs), sum(1 for m in mg if m < 5) / len(gs), sum(1 for m in mg if m >= 40) / len(gs)], 1e-6)
champs_ = [s for s in done if s['fin'] == 1]
eq('trend seed titles', TR['seedTitles'], [[k, v] for k, v in sorted(collections.Counter(s['seed'] for s in champs_).items())])
def played_round(s, k): return any(r['y'] == s['y'] and r['o'] == s['o'] and r['t'] == 'po' and r['w'] >= k for r in rows)
def fate_(ss): return [len(ss), sum(made(s) for s in ss), sum(played_round(s, 3) for s in ss), sum(played_round(s, 4) for s in ss), sum(s['fin'] == 1 for s in ss)]
appct = lambda s: (ap[(s['y'], s['o'])][0] + ap[(s['y'], s['o'])][2] / 2) / sum(ap[(s['y'], s['o'])][:3])
eq('trend #1 seeds', TR['top1'], fate_([s for s in done if s['seed'] == 1]))
eq('trend points leaders', TR['pfLead'], fate_([s for s in done if s['PF'] == max(x['PF'] for x in seasons if x['y'] == s['y'])]))
eq('trend all-play leaders', TR['apTop'], fate_([s for s in done if appct(s) >= max(appct(x) for x in seasons if x['y'] == s['y']) - 1e-12]))
known_ = [s for s in seasons if s['fin'] is not None or s.get('clinch') is not None]
def start3(s):
    rs = [r for r in reg if r['y'] == s['y'] and r['o'] == s['o'] and r['w'] <= 3]
    return (sum(r['res'] == 'W' for r in rs), sum(r['res'] == 'L' for r in rs)) if len(rs) == 3 else None
for k, n, p, t in TR['starts']:
    w, l = map(int, k.split('-')); lst = [s for s in known_ if start3(s) == (w, l)]
    eq(f'trend start {k}', [n, p, t], [len(lst), sum(made(s) for s in lst), sum(s['fin'] == 1 for s in lst)])
def nx(s):
    x = S.get((s['y'] + 1, s['o']))
    return x if x and (x['fin'] is not None or x.get('clinch') is not None) else None
mb = [s for s in known_ if made(s) and nx(s)]; xb = [s for s in known_ if not made(s) and nx(s)]
eq('trend playoffs again', TR['again'], [len(mb), sum(made(nx(s)) for s in mb), len(xb), sum(made(nx(s)) for s in xb)])
cn = [s for s in done if s['fin'] == 1 and nx(s)]; cd = [nx(s) for s in cn if nx(s)['fin'] is not None]
eq('trend champ next', TR['champNext'], [len(cn), sum(made(nx(s)) for s in cn), [[nx(s)['y'], s['o']] for s in cn if nx(s)['fin'] == 1],
   sum(x['fin'] for x in cd) / len(cd) if cd else None, len(cd), [[nx(s)['y'], s['o']] for s in cn if not made(nx(s))]], 1e-6)
ln = [s for s in done if s['fin'] == s['n'] and nx(s)]; ld = sorted([nx(s) for s in ln if nx(s)['fin'] is not None], key=lambda x: (x['fin'], x['y']))
eq('trend last next', TR['lastNext'], [len(ln), sum(made(nx(s)) for s in ln), sum(x['fin'] for x in ld) / len(ld) if ld else None, len(ld),
   [ld[0]['y'], ld[0]['o'], ld[0]['fin']] if ld else None, [[nx(s)['y'], s['o']] for s in ln if nx(s)['fin'] is not None and nx(s)['fin'] == nx(s)['n']]], 1e-6)
cnum = {}
for o in owners:
    for i, s in enumerate(sorted([s for s in seasons if s['o'] == o], key=lambda s: s['y'])): cnum[(s['y'], o)] = i + 1
for a, b, n, apm, pm, por, t in TR['exp']:
    ss = [s for s in seasons if a <= cnum[(s['y'], s['o'])] <= b]; kn = [s for s in ss if s in known_]
    eq(f'trend experience {a}-{b}', [n, apm, pm, por, t], [len(ss), statistics.mean(appct(s) for s in ss), statistics.mean(spct(s) for s in ss), sum(made(s) for s in kn) / len(kn), sum(s['fin'] == 1 for s in ss)], 1e-6)
rk = [s for s in seasons if cnum[(s['y'], s['o'])] == 1 and s['y'] > years[0]]
eq('trend rookies', TR['rookies'], [len(rk), statistics.mean(appct(s) for s in rk), sum(made(s) for s in rk), sum(1 for s in rk if s in known_), [[s['y'], s['o']] for s in rk if s['fin'] == 1]], 1e-6)
por_ = [r for r in rows if r['t'] == 'po']; own = lambda r: S[(r['y'], r['o'])]['PF'] / (S[(r['y'], r['o'])]['W'] + S[(r['y'], r['o'])]['L'] + S[(r['y'], r['o'])]['T'])
eq('trend playoff scoring', TR['poDrop'], [len(por_), statistics.mean(r['pf'] / own(r) for r in por_), sum(1 for r in por_ if r['pf'] < own(r)), statistics.mean(r['pf'] / lppg[r['y']] for r in por_),
   statistics.mean(r['pf'] / own(r) for r in por_ if S[(r['y'], r['o'])]['fin'] == 1)], 1e-6)
eq('trend by week', TR['byWeek'], [[w, len(lst), statistics.mean(r['pf'] / lppg[r['y']] for r in lst)] for w in sorted({r['w'] for r in reg}) for lst in [[r for r in reg if r['w'] == w]]], 1e-6)
fm = []
for o in owners:
    ss = sorted([s for s in seasons if s['o'] == o], key=lambda s: s['y'])
    if o in active and len(ss) >= 6:
        rec_, bef = statistics.mean(appct(s) for s in ss[-3:]), statistics.mean(appct(s) for s in ss[:-3]); fm.append([o, rec_, bef, rec_ - bef, [s['y'] for s in ss[-3:]]])
eq('trend playoff rate', TR['poRate'], [len(known_), sum(made(s) for s in known_)])
eq('trend form', sorted(TR['form']), sorted(fm), 1e-6)
eq('trend form order', [x[3] for x in TR['form']], sorted([x[3] for x in fm], reverse=True), 1e-6)
print(f'{checks} checks, {len(fails)} failures')
for f in fails[:40]: print('FAIL', f)
live = sorted({s['y'] for s in seasons if s['fin'] is None})
eq('liveYear', J['liveYear'], live[-1] if live else None); eq('pending awards', J['pending'], live)
eq('doneYears', J['doneYears'], sorted({s['y'] for s in done})); eq('champ count', len(J['champs']), len({s['y'] for s in done}))
print(f'{checks} checks after pending checks, {len(fails)} failures')
print('All Time Totals sheet differences:', len(sheet_diffs))
for d in sheet_diffs: print('  ', d)
