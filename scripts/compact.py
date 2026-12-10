import json, sys
d = json.load(open(sys.argv[1]))
owners = sorted({s['o'] for s in d['seasons']})
ix = {o: i for i, o in enumerate(owners)}
T = {'reg': 0, 'po': 1, 'cons': 2}
n = lambda v: int(v) if v == int(v) else v
out = {'owners': [[o, d['nick'][o]] for o in owners],
       'cols': {'games': 'y,type(0 reg/1 playoff/2 cons),week or round,winner,winnerTeam,winnerScore,loser,loserTeam,loserScore', 'seasons': 'y,owner,seed,finish,team,W,L,T,PF,PA,moves,teams,clinch (live season only: bye, po or out)'},
       'games': [[g['y'], T[g['t']], g['w'], ix[g['wo']], g['wt'], n(g['ws']), ix[g['lo']], g['lt'], n(g['ls'])] for g in d['games']],
       'seasons': [[s['y'], ix[s['o']], s['seed'], s['fin'], s['team'], s['W'], s['L'], s['T'], n(s['PF']), n(s['PA']), s['moves'], s['n'], s.get('clinch')] for s in d['seasons']]}
json.dump(out, open(sys.argv[2], 'w'), separators=(',', ':'))
