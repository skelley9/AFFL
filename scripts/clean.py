import openpyxl, re, json, sys, collections

SRC = sys.argv[1]
OUT = sys.argv[2]

CANON = {
    'finn kelley': 'Finn Kelley', 'seamus kelley': 'Seamus Kelley', 'chris martin': 'Chris Martin',
    'pj hennessey': 'PJ Hennessey', 'matthew hennessey': 'Matthew Hennessey', 'brandon walsh': 'Brandon Walsh',
    'danny quinn': 'Danny Quinn', 'ryan kelly': 'Ryan Kelly', 'jackson kelley': 'Jackson Kelley',
    'nevin kelley': 'Nevin Kelley', 'john cotter': 'John Cotter', 'joseph walsh': 'Joseph Walsh',
    'colin ridge': 'Colin Ridge', 'bernardo costa': 'Bernardo Costa', 'declan aidan': 'Declan Aidan',
    'tim denehy': 'Tim Denehy', 'matt jeannetti': 'Matt Jeannetti', 'james golden': 'James Golden',
    'matty ferreira': 'Matty Ferreira', 'anthony deangelis': 'Anthony DeAngelis', 'jason denehy': 'Jason Denehy',
    'abdallah khalil': 'Abdallah Khalil',
}
NICK = {
    'Seamus Kelley': 'Skell', 'Finn Kelley': 'Finn', 'Matthew Hennessey': 'Matt', 'Chris Martin': 'Chris',
    'PJ Hennessey': 'PJ', 'Nevin Kelley': 'Nevin', 'Ryan Kelly': 'RKelly', 'Danny Quinn': 'DQ',
    'Jackson Kelley': 'Swaggy', 'Brandon Walsh': 'Brandon', 'Colin Ridge': 'Ridger', 'Bernardo Costa': 'Bahia',
    'Joseph Walsh': 'Joey', 'John Cotter': 'Cotter', 'Declan Aidan': 'Declan', 'Tim Denehy': 'Tim',
    'Matt Jeannetti': 'Jeanetti', 'James Golden': 'James', 'Matty Ferreira': 'Matty F',
    'Anthony DeAngelis': 'Anthony', 'Jason Denehy': 'Jason', 'Abdallah Khalil': 'Abdallah',
}

def canon(n):
    if n is None: return None
    k = re.sub(r'\s+', ' ', str(n)).strip().lower()
    if k not in CANON: raise ValueError('unknown owner ' + repr(n))
    return CANON[k]

def fix_text(t):
    # Excel export mangles emoji into _xHHHH_ escapes over UTF-8 bytes read as Latin-1; undo that, dropping any cut-off character
    if t is None or not re.search(r'_x[0-9a-fA-F]{4}_', t): return t
    t = re.sub(r'_x([0-9a-fA-F]{4})_', lambda m: chr(int(m.group(1), 16)), t)
    try: return t.encode('latin-1').decode('utf-8', errors='ignore').strip()
    except UnicodeEncodeError: return t

def team(t):
    if t is None: return None
    t = fix_text(str(t))
    return re.sub(r'\s*\((?:-?\d+-\d+-\d+|\d+ Pts)\)\s*$', '', str(t)).strip()

wb = openpyxl.load_workbook(SRC, data_only=True)

# ---- games
games, byes = [], []
ws = wb['Every Scoreboard Win and loss']
for r in ws.iter_rows(min_row=2, max_col=8, values_only=True):
    if r[0] is None: continue
    yr = int(r[0]); wk = r[1]
    wks = str(wk).strip().lower()
    if wks == 'bye':
        byes.append({'y': yr, 'o': canon(r[4]), 'team': team(r[3])}); continue
    if isinstance(wk, (int, float)):
        typ, rnd = 'reg', int(wk)
    elif wks.startswith('round'):
        typ, rnd = 'po', int(wks.split()[1])
    elif wks == 'cons':
        typ, rnd = 'cons', 0
    else:
        raise ValueError(wk)
    a, b = float(r[2]), float(r[5])
    games.append({'y': yr, 't': typ, 'w': rnd, 'wo': canon(r[4]), 'wt': team(r[3]), 'ws': a,
                  'lo': canon(r[7]), 'lt': team(r[6]), 'ls': b, 'tie': a == b})

# Fix: 2011 wk 11 Finn vs Seamus is logged 95-94, but both season lines (standings + PF/PA) show a 94-94 tie
for g in games:
    if g['y'] == 2011 and g['t'] == 'reg' and g['w'] == 11 and g['wo'] == 'Finn Kelley' and g['lo'] == 'Seamus Kelley':
        g['ws'] = 94.0; g['tie'] = True

# ---- seasons
seasons = []
ws = wb['Every Season']
for r in ws.iter_rows(min_row=2, max_col=17, values_only=True):
    if r[0] is None: continue
    tm = fix_text(re.sub(r'\s*\(.*\)\s*$', '', str(r[4])).strip())
    seasons.append({'y': int(r[0]), 'o': canon(r[1]), 'seed': int(r[2]), 'fin': int(r[3]), 'team': tm,
                    'W': int(r[6]), 'L': int(r[7]), 'T': int(r[8]), 'PF': float(r[10]), 'PA': float(r[11]),
                    'moves': (int(r[15]) if isinstance(r[15], (int, float)) else None), 'n': int(r[16])})

# fill a team name the scoreboard left blank with that manager's team name for the season
season_team = {(x['y'], x['o']): x['team'] for x in seasons}
for g in games:
    for side in ('w', 'l'):
        if not g[side + 't']:
            g[side + 't'] = season_team[(g['y'], g[side + 'o'])]
            print('filled blank team name', g['y'], g['w'], g[side + 'o'], '->', g[side + 't'])

# ---- cross-check reg season W/L/PF from games vs season sheet
agg = collections.defaultdict(lambda: [0, 0, 0, 0.0, 0.0])
for g in games:
    if g['t'] != 'reg': continue
    for o, s, os_, win in ((g['wo'], g['ws'], g['ls'], True), (g['lo'], g['ls'], g['ws'], False)):
        a = agg[(g['y'], o)]
        if g['tie']: a[2] += 1
        elif win: a[0] += 1
        else: a[1] += 1
        a[3] += s; a[4] += os_
bad = 0
for s in seasons:
    a = agg[(s['y'], s['o'])]
    if (a[0], a[1], a[2]) != (s['W'], s['L'], s['T']) or abs(a[3] - s['PF']) > 1.5 or abs(a[4] - s['PA']) > 1.5:
        bad += 1
        print('MISMATCH', s['y'], s['o'], (s['W'], s['L'], s['T'], s['PF'], s['PA']), a)
print('games', len(games), 'byes', len(byes), 'seasons', len(seasons), 'mismatches', bad)
print(collections.Counter(g['t'] for g in games), 'ties', sum(g['tie'] for g in games))

# ---- seed rulings (commissioner): ties count half a win; tied records go by points for, except 2016,
# which used head-to-head among the tied teams first (the 2016 playoff pairings only fit those seeds)
SEED_FIX = {
    # 2025: Skell's 8-4-1 (.654) beats Bahia's 8-5 (.615); the per-year tab and the bracket (Skell vs 6th, Bahia vs 5th) agree
    (2025, 'Seamus Kelley'): 3, (2025, 'Bernardo Costa'): 4,
    # 2016 6-6 group: Matt 0-3 vs the others; Joey, Nevin, Swaggy 2-1, then points for
    (2016, 'Joseph Walsh'): 5, (2016, 'Nevin Kelley'): 6, (2016, 'Jackson Kelley'): 7, (2016, 'Matthew Hennessey'): 8,
    # 2016 4-8 group: DQ 3-0 vs the others, PJ beat Chris
    (2016, 'Danny Quinn'): 10, (2016, 'PJ Hennessey'): 11, (2016, 'Chris Martin'): 12,
}
for x in seasons:
    k = (x['y'], x['o'])
    if k in SEED_FIX and SEED_FIX[k] != x['seed']:
        print('seed ruling', x['y'], x['o'], x['seed'], '->', SEED_FIX[k]); x['seed'] = SEED_FIX[k]
for y in sorted({x['y'] for x in seasons}):
    assert sorted(x['seed'] for x in seasons if x['y'] == y) == list(range(1, sum(x['y'] == y for x in seasons) + 1)), ('seeds', y)

# ---- final standings ruling: elimination round, then seed (consolation games never change a finish)
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from finish import finishes
nchg = 0
for y in sorted({x['y'] for x in seasons}):
    f = finishes(games, seasons, y)
    for x in seasons:
        if x['y'] == y and f[x['o']] != x['fin']:
            print('finish ruling', y, x['o'], x['fin'], '->', f[x['o']]); x['fin'] = f[x['o']]; nchg += 1
print('finish changes', nchg)

json.dump({'games': games, 'byes': byes, 'seasons': seasons, 'nick': NICK}, open(OUT, 'w'))
