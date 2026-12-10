# AFFL Record Book

The AFFL is a 12-team fantasy football league that started in 2010. This repo holds its record-book website. The live site is served by GitHub Pages from `docs/`.

## Layout
- `docs/` is the site. It has no build step: plain HTML and JS, with d3 v7.9.0 loaded from cdnjs and Barlow fonts from Google Fonts.
  - `index.html` holds the whole UI. The tabs are Overview, Top 25, All-Time, Managers, Compare, Rivalries, All-Play, Luck, Deep Dives, By Week, Awards, Records, Seasons, Team Names, Quiz, Game Finder and Steezepot. Routing uses the URL hash. An "All pages" menu groups the tabs with one-line descriptions, each tab gets an "On this page" bar built from its card headings, and the search box also finds section titles.
  - `engine.js` does every stat. `AFFL.build(raw)` and `AFFL.buildSteeze(raw)` work in the browser and in node.
  - `data.json` is the league data in compact form.
    - games: `[y, type (0 reg / 1 po / 2 cons), wk, winnerIdx, winnerTeam, winnerScore, loserIdx, loserTeam, loserScore]`
    - seasons: `[y, o, seed, fin, team, W, L, T, PF, PA, moves, n]`
  - `steeze.json` is the Steezepot in-season tournament.
- `data/source/` holds the original workbooks: the record book and the Steezepot.
- `data/clean.json` is the normalized league data. `data/clean_thru2025.json` is the same data before 2026 was added.
- `data/2026/schedules.py` is the 2026 regular season, transcribed from the league app.
- `scripts/` are the pipeline scripts. `audit/` is an independent Python re-implementation of every stat. `test/` holds Playwright screenshot and click-through tests.

## Rebuild and verify (run all of it after any data or engine change)
```
python3 scripts/clean.py data/source/affl_record_book.xlsx data/clean_thru2025.json   # only if the workbook changes
python3 scripts/add2026.py data/2026 data/clean_thru2025.json data/clean.json         # validates 2026 six ways, then merges
python3 scripts/compact.py data/clean.json docs/data.json
python3 scripts/steeze_build.py data/source/steezepot.xlsx docs/data.json docs/steeze.json
node audit/dump.js $PWD/docs/engine.js $PWD/docs/data.json $PWD/docs/steeze.json > /tmp/js.json
python3 audit/check.py data/clean.json /tmp/js.json docs/steeze.json data/source/affl_record_book.xlsx
```
The audit must end with `0 failures` and `All Time Totals sheet differences: 0`. The browser tests are `python3 test/shot.py` and `python3 test/interact.py`. They need Playwright and a local d3 (`D3_PATH`, plus `CHROME` if needed), and both must print `ERRORS []`.

## League rules and rulings (settled by the commissioner; do not change)
- Nicknames: Ryan Kelly is "RKelly" and Seamus Kelley is "Skell". The full map is in `scripts/clean.py` (NICK).
- 2011 Week 11, Finn vs Skell, is a 94–94 tie. The workbook logs 95–94, but both season lines say tie.
- 2013 quarterfinal, RKelly vs Declan, ended 64–64. RKelly advanced on a tiebreaker, and it counts as a playoff W for RKelly (`g.tb`).
- The 6-point games are real. Matt's 2023 quarterfinal 6 gets an asterisk for tanking (`g.tank`).
- Seeds go by win% (a tie counts half a win). Tied records go by points for, except 2016, which used head-to-head among the tied teams first (the 2016 playoff pairings only fit those seeds). 2025 seeds Skell 3rd and Bahia 4th. The overrides live in `SEED_FIX` in `scripts/clean.py`.
- Final standings: the playoff round a team was eliminated in sets its band (champion, runner-up, semifinal losers, quarterfinal losers, wild-card losers, then teams that missed the playoffs), and seed orders teams inside a band. Consolation games never change a finish. `scripts/finish.py` derives every finish this way, and `audit/check.py` re-derives it independently. When the 2026 playoff games are added, run `finish.py` on 2026 too instead of typing finishes in.
- A clinched playoff berth counts as a playoff trip before any playoff game is played (`clinch` on live-season lines: bye, po or out, from the standings markers z, x and e).
- Co-managed teams count for Brandon (STEEZE enthusiasts) and DQ (The Boxer Browns).
- A season with `fin = null` has playoffs in progress. Records and luck count it. Finishes, titles and lasts do not (`s.done`, `D.liveYear`).
- Steezepot is kept fully separate from league stats, and Steeze teams never show manager names.
  - Steezegiving started in 2024.
  - Color Rush replaced Dansby.
  - Bronze Steeze is a points race.
  - Broncos Country's 2025 kicker points are 28.
  - The Steeze workbook has Swaggy's 2026 Week 7 score as 136 while the league scoreboard has 137. It is left at 136 on purpose.

## Working style
- Add, never remove. Keep every existing stat, tab and detail unless asked.
- Accuracy is the top priority. Every new stat gets an independent check in `audit/check.py`.
- Avoid em dashes in UI copy.

## Season rankings and Elo (Top 25 tab, engine `rankings` and `elo`)
- Season Score (completed seasons, 0 to 100): percentiles among completed seasons, weighted all-play 22%, pts/game vs league avg 18%, win% 15%, point diff per game vs avg 5%, Weeks 7+ win% 5%, playoff result 28% (champ 1, runner-up .75, semis .55, quarters .35, wild card .15, missed 0), playoff pts/game vs avg 7%. Regular-season score covers every season, live included.
- Title Score (champions only, percentiles among champions): all-play 18%, pts/game vs avg 14%, win% 10%, point diff 5%, Weeks 7+ 5%, playoff pts/game vs avg 16%, playoff margin per game vs avg 16%, low playoff luck per game 10%, seed 6%. Shown as "Every title, ranked".
- Playoff luck per game = result (W 1, T .5, L 0) minus the share of that year's regular-season scores the team's score beat (ties half). Lucky wins / unlucky losses are judged against the week's median score.
- Elo: regular season and playoffs in order, consolation excluded, K 24, each season starts 75% of the way from 1500 to the old rating. A tiebreak playoff win counts as a win.
- Live playoff odds (`D.odds`, 10-team live bracket only): each game is P = Phi((muA - muB) / sqrt(sdA^2 + sdB^2)) from the two teams' live-season weekly scores (sample sd); fixed bracket 7v10, 8v9, 1 vs 8/9, 2 vs 7/10, 3v6, 4v5, semis (1/8/9 side vs 4/5 side) and (2/7/10 side vs 3/6 side), no reseeding. Played playoff games are fixed to their real result. The audit enumerates all 512 outcomes.
- Time machine: each regular-season score times (all-time average regular-season score / that year's league average), then every score of one season vs every score of the other (ties half).
- Playoff streaks and droughts run over a manager's consecutive league seasons; clinched berths count as made, a live 'out' counts as missed. Title droughts count completed seasons since the last title (or since debut) for current managers.
- All of it is re-derived independently in `audit/check.py`. Change the weights in both places.

## All-Play and FFPI (All-Play tab, engine `ffpi`)
- Weekly all-play: each week a score is played against every other team that week (ties half). Season all-play % and expected wins come from that.
- FFPI: each regular-season and playoff score is era-adjusted to pf × allRegAvg / leaguePPG[y], rounded to 1e-6. Its percentile is the share of every other score in the pool that it beats, ties half. There are two pools: regular season only (`ff`) and regular season plus playoffs (`ffAll`); consolation is excluded.
- Season FFPI = 100 × mean regular-season `ff` (`s.ffpi`), with `s.ffpiAll` over regular season plus playoffs. Career FFPI (`c.ffpi`, `c.ffpiAll`, `c.ffpiPO`) is the same mean over every career score. `c.ffRec` is the all-time all-play record: every regular-season score against every other regular-season score in league history.
- All of it is re-derived independently in `audit/check.py`.
