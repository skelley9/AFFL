import json, sys, collections, openpyxl, re
def streaks(games):
    # games: list of (y, order, a, b, sa, sb, adv) chronological per pair
    pairs = collections.defaultdict(list)
    for g in games: pairs[tuple(sorted((g[2], g[3])))].append(g)
    res = []
    for k, gs in pairs.items():
        gs.sort(key=lambda g: (g[0], g[1]))
        cur = None
        for g in gs:
            y, o, a, b, sa, sb, adv = g
            w = a if sa > sb else b if sb > sa else adv   # tie: whoever advanced (playoffs) or None
            if w is not None and cur and cur[0] == w: cur[1] += 1; cur[3] = (y, o)
            else:
                if cur: res.append(cur)
                cur = [w, 1, (y, o), (y, o), k] if w is not None else None
        if cur: res.append(cur)
    return sorted(res, key=lambda r: (-r[1], r[2]))

# check 2: cleaned data, independent code
C = json.load(open(sys.argv[1]))
order = lambda g: g['w'] if g['t'] == 'reg' else 20 + g['w']
gs = []
for g in C['games']:
    if g['t'] == 'cons': continue
    adv = g['wo'] if (g['ws'] == g['ls'] and g['t'] == 'po') else None   # 2013 tie: winner column advanced
    gs.append((g['y'], order(g), g['wo'], g['lo'], g['ws'], g['ls'], adv))
r2 = streaks(gs)
print('CHECK 2 (cleaned data):'); [print('  ', r[0], r[1], r[2], '->', r[3]) for r in r2[:12]]

# check 3: straight from the original spreadsheet tab, own name cleanup
wb = openpyxl.load_workbook(sys.argv[2], data_only=True)
nm = lambda s: re.sub(r'\s+', ' ', str(s)).strip().lower()
gs3 = []
for r in wb['Every Scoreboard Win and loss'].iter_rows(min_row=2, max_col=8, values_only=True):
    if r[0] is None: continue
    wk = str(r[1]).strip().lower()
    if wk in ('bye', 'cons'): continue
    o = int(float(r[1])) if wk.replace('.', '').isdigit() else 20 + int(wk.split()[1])
    a, b, sa, sb = nm(r[4]), nm(r[7]), float(r[2]), float(r[5])
    if int(r[0]) == 2011 and o == 11 and {a, b} == {'finn kelley', 'seamus kelley'}: sa = sb = 94.0   # the agreed tie fix
    adv = a if (sa == sb and o > 20) else None
    gs3.append((int(r[0]), o, a, b, sa, sb, adv))
r3 = streaks(gs3)
print('CHECK 3 (original spreadsheet):'); [print('  ', r[0], r[1], r[2], '->', r[3]) for r in r3[:12]]
