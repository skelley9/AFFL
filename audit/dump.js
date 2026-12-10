const E = require(process.argv[2]); const D = E.build(require(process.argv[3])); const S = E.buildSteeze(require(process.argv[4]));
const N = i => D.owners[i].name;
const out = {};
out.career = D.career.map(c => ({ o: N(c.o), n: c.n, W: c.W, L: c.L, T: c.T, PF: c.PF, PA: c.PA, titles: c.titles, runnerUps: c.runnerUps, lasts: c.lasts, topSeeds: c.topSeeds, pfCrowns: c.pfCrowns,
  poApps: c.poApps, po: [c.po.W, c.po.L, c.po.T, c.po.PF, c.po.PA], finals: c.finals, highs: c.highs, lows: c.lows, apw: c.apw, apl: c.apl, apt: c.apt, luck: +c.luck.toFixed(6), avgFin: c.avgFin == null ? null : +c.avgFin.toFixed(6), ppgPlus: +c.ppgPlus.toFixed(6) }));
out.seasonLuck = D.seasons.map(s => [s.y, N(s.o), +s.luck.toFixed(6), +s.apPct.toFixed(6), s.highs, s.lows]);
const H = D.h2h(); out.h2h = {}; D.owners.forEach(a => D.owners.forEach(b => { const c = H[a.id][b.id]; if (c.G) out.h2h[a.name + '|' + b.name] = [c.W, c.L, c.T, c.po]; }));
const Hc = D.h2h({ cons: true }); out.h2hCons = {}; D.owners.forEach(a => D.owners.forEach(b => { const c = Hc[a.id][b.id]; if (c.G) out.h2hCons[a.name + '|' + b.name] = [c.W, c.L, c.T]; }));
out.streakWin = D.records.streaks.win.slice(0, 8).map(s => [N(s.o), s.len, s.start.y, s.start.wk, s.end.y, s.end.wk]);
out.streakLoss = D.records.streaks.loss.slice(0, 8).map(s => [N(s.o), s.len, s.start.y, s.start.wk, s.end.y, s.end.wk]);
out.awards = D.awards.map(a => ({ y: a.y, champ: a.champ.map(N), runnerUp: a.runnerUp.map(N), topSeed: a.topSeed.map(N), last: a.last.map(N), pfLeader: a.pfLeader.map(N), bestTeam: a.bestTeam.map(N), lucky: a.lucky.map(N), unlucky: a.unlucky.map(N),
  highGame: a.highGame.map(r => [N(r.o), r.pf]), lowGame: a.lowGame.map(r => [N(r.o), r.pf]), blowout: a.blowout.map(g => [N(g.w), g.margin]), heartbreak: a.heartbreak.map(r => [N(r.o), r.pf]) }));
out.close5 = D.closeGames(5).map(c => [N(c.o), c.W, c.L, c.T]);
out.close10 = D.closeGames(10).map(c => [N(c.o), c.W, c.L, c.T]);
out.halves = D.halves.map(h => [N(h.o), h.early.W, h.early.L, h.early.T, h.late.W, h.late.L, h.late.T]);
out.weekGrid = D.weekGrid.map(g => [N(g.o), g.cells.map(c => [c.wk, c.W, c.L, c.T])]);
out.byWeek = D.byWeekNum.map(w => [w.wk, w.n, +w.avg.toFixed(6)]);
out.start4 = D.startAfter(4).map(g => [g.k, g.n, g.titles, g.lasts, +g.avgFin.toFixed(6)]);
out.start3 = D.startAfter(3).map(g => [g.k, g.n, g.titles]);
out.start6 = D.startAfter(6).map(g => [g.k, g.n, g.titles]);
out.seeds = D.seedOutcomes.map(s => [s.seed, s.n, s.titles, s.finals, +s.avgFin.toFixed(6), s.lasts]);
out.swap = {}; D.years.forEach(y => { const sw = D.scheduleSwap(y); out.swap[y] = {}; sw.ids.forEach(a => sw.ids.forEach(b => { const c = sw.m[a][b]; out.swap[y][N(a) + '|' + N(b)] = [c.W, c.L, c.T]; })); });
out.ranks = {}; D.years.forEach(y => { const wr = D.weeklyRanks(y); out.ranks[y] = {}; wr.ids.forEach(o => { out.ranks[y][N(o)] = wr.ranks[o].map(p => p.rank); }); });
out.vol = D.volatility.map(v => [N(v.o), +v.mean.toFixed(6), +v.sd.toFixed(6)]);
out.race = D.winsRace.map(w => [N(w.o), w.pts.map(p => [p.y, p.total])]);
out.moves = [D.moves.seasons.length, +D.moves.rPct.toFixed(6)];
const need = D.winByScore(2018, D.lastYear); out.need = need.bins.map(b => [b.lo, b.W, b.L, b.T]);
out.recHigh = D.records.highScore.map(r => [N(r.o), r.pf, r.y]); out.recLow = D.records.lowScore.map(r => [N(r.o), r.pf, r.y]);
out.recBlow = D.records.blowout.map(g => [N(g.w), g.margin, g.y]); out.recClose = D.records.closest.map(g => [N(g.w), g.margin, g.y]);
out.lucky = D.records.lucky.map(s => [N(s.o), s.y]); out.unlucky = D.records.unlucky.map(s => [N(s.o), s.y]);
out.ties = D.records.ties.length;
out.pending = D.awards.filter(a => a.pending).map(a => a.y); out.liveYear = D.liveYear; out.doneYears = D.doneYears;
out.champs = D.champs.map(c => [c.y, N(c.o), c.seed, c.final.ws, c.final.ls, N(c.ru), N(c.last), N(c.top)]);
out.seasonX = D.seasons.map(s => [s.y, N(s.o), s.score == null ? null : +s.score.toFixed(6), +s.regScore.toFixed(6), +s.poLuck.toFixed(6), +s.luckAll.toFixed(6), s.band, [s.early.W, s.early.L, s.early.T], [s.late.W, s.late.L, s.late.T], s.luckyWins.length, s.unluckyLosses.length]);
out.rankings = Object.fromEntries(['best', 'bestReg', 'luckyReg', 'unluckyReg', 'luckyAll', 'unluckyAll', 'bestChamps', 'bestNonChamps', 'luckyRuns', 'unluckyExits'].map(k => [k, D.rankings[k].map(s => [s.y, N(s.o)])]));
out.titleRank = D.rankings.allChamps.map(s => [s.y, N(s.o), +s.titleScore.toFixed(6)]);
out.elo = D.elo.map(e => [N(e.o), +e.current.toFixed(6), +e.peak.r.toFixed(6), e.peak.y, e.ends.map(x => [x.y, +x.r.toFixed(6)])]);
out.odds = D.odds ? D.odds.teams.map(t => [N(t.o), t.seed, +t.qf.toFixed(9), +t.sf.toFixed(9), +t.final.toFixed(9), +t.title.toFixed(9)]) : null;
out.poStreaks = D.poStreaks.po.map(r => [N(r.o), r.len, r.start, r.end, r.active]); out.missStreaks = D.poStreaks.miss.map(r => [N(r.o), r.len, r.start, r.end, r.active]);
out.droughts = D.droughts.map(d => [N(d.o), d.n, d.last]);
{ const C = D.rankings.allChamps; out.tm = []; C.forEach(a => C.forEach(b => out.tm.push([a.y, N(a.o), b.y, N(b.o), +D.timeMachine(a, b).p.toFixed(9)]))); }
out.legacy = D.legacy.map(c => [N(c.o), +c.legacy.toFixed(6), c.doneN]);
out.rivalries = D.rivalries.map(p => [N(p.a), N(p.b), +p.score.toFixed(6), p.run.len, N(p.run.who), +p.close.toFixed(6)]);
out.ffCareer = D.career.map(c => [N(c.o), +c.ffpi.toFixed(6), +c.ffpiAll.toFixed(6), c.ffpiPO == null ? null : +c.ffpiPO.toFixed(6), [c.ffRec.W, c.ffRec.L, c.ffRec.T], +c.ffXW.toFixed(6)]);
out.ffSeason = D.seasons.map(s => [s.y, N(s.o), +s.ffpi.toFixed(6), +s.ffpiAll.toFixed(6)]);
out.ffBest = D.ffpi.bestWeeks.map(r => [r.y, r.wk, N(r.o), r.pf]);
out.apWeeks = D.rows.filter(r => r.type === 'reg').map(r => [r.y, r.wk, N(r.o), r.apw, r.apl, r.apt]);
// steeze
out.sz = { table: S.table.map(t => ({ t: t.t, mgr: t.mgr, years: t.years, W: t.W, L: t.L, T: t.T, PF: t.PF, PA: t.PA, gold: t.gold, silver: t.silver, bronze: t.bronze, sg: t.sgWins, avgPlace: +t.avgPlace.toFixed(6) })),
  standings: S.standings.map(st => [st.y, st.line.map(l => [l.t, l.W, l.L, l.PF, l.PA, l.KP, l.seed])]),
  place: S.place, h2h: Object.fromEntries(S.teams.flatMap(a => S.teams.map(b => [a + '|' + b, [S.h2h[a][b].W, S.h2h[a][b].L, S.h2h[a][b].T]]))) };
console.log(JSON.stringify(out));
