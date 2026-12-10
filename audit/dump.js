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
out.sup = D.superlatives.map(x => [x.k, x.holders.map(N), x.pool.length ? x.pool[0].v : null, x.runnerUp ? x.runnerUp.v : null, x.pool.length]);
// ---- Arcade puzzles (docs/games.js), sampled with fixed seeds
{
  const G = require(require('path').join(require('path').dirname(process.argv[2]), 'games.js')).make(D);
  const K = (type, k) => type === 'mgr' ? N(k) : k;
  out.arc = {};
  out.arc.events = G.events.filter(e => e.src === 'affl').map(e => ({ kind: e.kind, y: e.y, type: e.type, wk: e.wk, date: e.date, text: e.text, fact: Object.fromEntries(Object.entries(e.fact).map(([k, v]) => [k, ['o', 'a', 'b', 'w'].includes(k) ? N(v) : v])) }));
  out.arc.nfl = G.NFL.map(e => [e.date, e.text]);
  out.arc.timelines = []; for (let i = 0; i < 400; i++) { const t = G.timeline('seed' + i); out.arc.timelines.push(t.cards.map(c => [c.src, c.kind || 'nfl', c.date, c.id])); }
  out.arc.deep = G.usable.map(t => ({ id: t.id, p: t.id === 'beatpo' || t.id.startsWith('y') && t.id !== 'yseed1champ' && t.id !== 'ylowchamp' ? (t.p == null ? null : N(t.p)) : t.p, type: t.type, q: t.q, answers: G.depthsOf(t.ans).map(a => [K(t.type, a.k), a.c, a.depth]) }));
  out.arc.dailyDeep = []; for (let i = 0; i < 100; i++) out.arc.dailyDeep.push(G.deepDive('seed' + i).map(p => p.q));
  const r = G.rng('audit');
  out.arc.finger = []; for (let i = 0; i < 300; i++) { const f = G.fingerprint(r); out.arc.finger.push([f.y, N(f.o), f.scores.map(x => x.pf), f.W, f.L, f.T, +f.avg.toFixed(6), f.opts.map(N)]); }
  out.arc.windows = []; for (let i = 0; i < 300; i++) { const w = G.windowQ(r); if (w) out.arc.windows.push([w.from.y, w.from.wk, w.to.y, w.to.wk, w.k, N(w.answer), w.table.map(x => [N(x.o), x.G, x.W, x.L, x.T, +x[w.k].toFixed(6)]), w.opts.map(N)]); }
  out.arc.hl = []; let prev = null; for (let i = 0; i < 500; i++) { const h = G.hlPair(r, i % 7 ? prev : null); out.arc.hl.push([h.k, h.a.y, N(h.a.o), h.va, h.b.y, N(h.b.o), h.vb]); prev = h; }
  out.arc.who = []; for (let i = 0; i < 300; i++) { const w = G.whoAmI(r); out.arc.who.push([N(w.o), w.nameYear, w.clues]); }
  out.arc.grids = []; for (let i = 0; i < 300; i++) { const g = G.grid('seed' + i); out.arc.grids.push(g ? [g.rows.map(x => x.k), g.cols.map(x => x.k), g.cells.map(c => c.map(N))] : null); }
  out.arc.crit = Object.fromEntries(Object.entries(G.critSet).map(([k, v]) => [k, [...v].map(N).sort()]));
}

// ---- Win line, streaky, consistency, trends
{
  const r6 = x => x == null ? null : +x.toFixed(6);
  const LS = x => [x.G, x.hit, x.on, x.miss, x.W, x.L, x.T, x.hW, x.hL, x.hT, x.mW, x.mL, x.mT];
  out.wl = { line: Object.fromEntries(D.years.map(y => [y, [r6(D.winLine.seasonLine[y].med), r6(D.winLine.seasonLine[y].avg)]])), league: {}, byO: {}, bySeason: {}, streaks: {} };
  D.winLine.defs.forEach(d => { out.wl.league[d] = {}; out.wl.byO[d] = {}; out.wl.bySeason[d] = {};
    ['reg', 'all'].forEach(p => { out.wl.league[d][p] = LS(D.winLine.league[d][p]); out.wl.byO[d][p] = D.winLine.byO[d][p].map(x => [N(x.o), ...LS(x), r6(x.luck)]); out.wl.bySeason[d][p] = D.winLine.bySeason[d][p].map(x => [x.y, N(x.o), ...LS(x)]); });
    out.wl.streaks[d] = D.winLine.streaks[d].map(x => [N(x.o), x.hit ? [x.hit.len, x.hit.start.y, x.hit.start.wk] : null, x.miss ? [x.miss.len, x.miss.start.y, x.miss.start.wk] : null, x.cur ? [x.cur.h, x.cur.len] : null]); });
  out.streaky = D.streaky.map(x => [N(x.o), x.G, x.nW, x.nL, x.runs, r6(x.E), r6(x.z), [x.afterW.W, x.afterW.L, x.afterW.T], [x.afterL.W, x.afterL.L, x.afterL.T], x.maxW, x.maxL, x.cur ? [x.cur.res, x.cur.len] : null]);
  out.momentum = [[D.trends.momentum.W.W, D.trends.momentum.W.L, D.trends.momentum.W.T], [D.trends.momentum.L.W, D.trends.momentum.L.L, D.trends.momentum.L.T]];
  out.cons = D.consistency.map(x => [N(x.o), r6(x.wkSd), r6(x.p10), r6(x.p90), r6(x.apSd), r6(x.finSd), r6(x.ppSd), x.good, r6(x.apMin), r6(x.apMax)]);
  const T = D.trends, F = f => [f.n, f.po, f.semis, f.finals, f.titles];
  out.trends = { ppg: T.ppg.map(x => [x.y, r6(x.v)]), parity: T.parity.map(x => [x.y, r6(x.sd)]), margin: T.margin.map(x => [x.y, x.n, r6(x.avg), r6(x.close), r6(x.blow)]),
    seedTitles: T.seedTitles.map(x => [x.seed, x.n]), top1: F(T.top1), pfLead: F(T.pfLead), apTop: F(T.apTop), starts: T.starts.map(x => [x.k, x.n, x.po, x.titles]),
    again: [T.again.made, T.again.madeAgain, T.again.missed, T.again.missThenMade],
    champNext: [T.champNext.n, T.champNext.po, T.champNext.repeat.map(s => [s.y, N(s.o)]), r6(T.champNext.avgFin), T.champNext.nDone, T.champNext.missed.map(s => [s.y, N(s.o)])],
    lastNext: [T.lastNext.n, T.lastNext.po, r6(T.lastNext.avgFin), T.lastNext.nDone, T.lastNext.best ? [T.lastNext.best.y, N(T.lastNext.best.o), T.lastNext.best.fin] : null, T.lastNext.again.map(s => [s.y, N(s.o)])],
    exp: T.exp.map(x => [x.a, x.b, x.n, r6(x.ap), r6(x.pct), r6(x.poRate), x.titles]),
    rookies: [T.rookies.n, r6(T.rookies.ap), T.rookies.po, T.rookies.known, T.rookies.titles.map(s => [s.y, N(s.o)])],
    poDrop: [T.poDrop.n, r6(T.poDrop.ratio), T.poDrop.below, r6(T.poDrop.vsLeague), r6(T.poDrop.champRatio)],
    byWeek: T.byWeek.map(x => [x.wk, x.n, r6(x.rel)]), poRate: [T.poRate.n, T.poRate.made], form: T.form.map(x => [N(x.o), r6(x.recent), r6(x.before), r6(x.d), x.years]) };
}
console.log(JSON.stringify(out));
