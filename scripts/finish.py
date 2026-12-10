"""Final standings, by the commissioner's rule: the playoff round a team was eliminated in decides its band
(champion, runner-up, semifinal losers, quarterfinal losers, wild-card losers, then teams that missed the playoffs),
and regular-season seed orders teams inside a band. Consolation games never change a finish."""

def eliminated_round(games, y):
    """owner -> 5 champion, 4 lost the final, 3 lost a semifinal, 2 lost a quarterfinal, 1 lost a wild-card game.
    Owners missing from the result did not play in the playoffs. A tied playoff game eliminates whoever did not play the next round."""
    po = [g for g in games if g['y'] == y and g['t'] == 'po']
    played = lambda o, w: any(g['w'] == w and o in (g['wo'], g['lo']) for g in po)
    out = {}
    for g in po:
        for o in (g['wo'], g['lo']):
            if g['w'] == 4:
                if g['ws'] == g['ls']: raise ValueError(f'tied title game {y}')
                out[o] = 5 if o == g['wo'] else 4
            elif not played(o, g['w'] + 1):
                out[o] = g['w']
    return out

def finishes(games, seasons, y):
    """owner -> final place for season y (None for every team if that year's title game has not been played)."""
    ss = [s for s in seasons if s['y'] == y]
    if not any(g['y'] == y and g['t'] == 'po' and g['w'] == 4 for g in games):
        return {s['o']: None for s in ss}
    el = eliminated_round(games, y)
    order = sorted(ss, key=lambda s: (-el.get(s['o'], 0), s['seed']))
    return {s['o']: i for i, s in enumerate(order, 1)}
