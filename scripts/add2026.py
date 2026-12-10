"""Validate the 2026 transcription six ways, then merge it into clean.json.
Usage: add2026.py <schedules.py dir> <clean.json in> <clean.json out>"""
import sys, json, importlib.util, collections
spec = importlib.util.spec_from_file_location('s', sys.argv[1] + '/schedules.py'); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
err = []
# 1. every team has 13 games, result letter agrees with the score
for t, g in S.SCHED.items():
    if len(g) != 13: err.append((t, 'games', len(g)))
    for wk, (o, pf, pa, r) in enumerate(g, 1):
        if r != ('W' if pf > pa else 'L' if pf < pa else 'T'): err.append((t, wk, 'result letter', r, pf, pa))
# 2. mirror: each game appears on the opponent's schedule the same week with the scores swapped
for t, g in S.SCHED.items():
    for wk, (o, pf, pa, r) in enumerate(g, 1):
        oo, opf, opa, _ = S.SCHED[o][wk - 1]
        if (oo, opf, opa) != (t, pa, pf): err.append((t, wk, 'mirror', (o, pf, pa), (oo, opf, opa)))
# 3. each week has 6 games and every team plays exactly once
for wk in range(13):
    teams = [t for t in S.SCHED] + [S.SCHED[t][wk][0] for t in S.SCHED]
    if any(v != 2 for v in collections.Counter(teams).values()): err.append(('week', wk + 1, 'pairing'))
# 4. totals match the standings screenshot
for t, (W, L, T, PF, PA, seed) in S.STANDINGS.items():
    g = S.SCHED[t]
    calc = (sum(x[3] == 'W' for x in g), sum(x[3] == 'L' for x in g), sum(x[3] == 'T' for x in g), sum(x[1] for x in g), sum(x[2] for x in g))
    if calc != (W, L, T, PF, PA): err.append((t, 'standings', calc, (W, L, T, PF, PA)))
# 5. current streak matches the screenshot
for t, s in S.STREAKS.items():
    g = S.SCHED[t]; last = g[-1][3]; n = 0
    for x in reversed(g):
        if x[3] == last: n += 1
        else: break
    if f'{last}{n}' != s: err.append((t, 'streak', f'{last}{n}', s))
# 6. clinch markers agree with the seeds (10-team playoff, top 6 get byes)
for t, (W, L, T, PF, PA, seed) in S.STANDINGS.items():
    want = 'z' if seed <= 6 else 'x' if seed <= 10 else 'e'
    if S.CLINCH[t] != want: err.append((t, 'clinch', S.CLINCH[t], 'seed', seed))
print('2026 checks:', 'PASS' if not err else err)
if err: sys.exit(1)

C = json.load(open(sys.argv[2]))
C['games'] = [g for g in C['games'] if g['y'] != 2026]; C['seasons'] = [s for s in C['seasons'] if s['y'] != 2026]
seen = set()
for t, g in S.SCHED.items():
    for wk, (o, pf, pa, r) in enumerate(g, 1):
        k = (wk, frozenset((t, o)))
        if k in seen: continue
        seen.add(k)
        a, b = (t, o) if pf >= pa else (o, t)
        sa, sb = max(pf, pa), min(pf, pa)
        C['games'].append({'y': 2026, 't': 'reg', 'w': wk, 'wo': S.TEAMS[a][0], 'wt': S.TEAMS[a][1], 'ws': float(sa), 'lo': S.TEAMS[b][0], 'lt': S.TEAMS[b][1], 'ls': float(sb), 'tie': sa == sb})
for t, (W, L, T, PF, PA, seed) in S.STANDINGS.items():
    C['seasons'].append({'y': 2026, 'o': S.TEAMS[t][0], 'seed': seed, 'fin': None, 'team': S.TEAMS[t][1], 'W': W, 'L': L, 'T': T, 'PF': float(PF), 'PA': float(PA), 'moves': None, 'n': 12,
                         'clinch': {'z': 'bye', 'x': 'po', 'e': 'out'}[S.CLINCH[t]]})
print('games', sum(g['y'] == 2026 for g in C['games']), 'seasons', sum(s['y'] == 2026 for s in C['seasons']))
json.dump(C, open(sys.argv[3], 'w'))
