/* AFFL stats engine: turns the raw game log + season lines into every derived stat the site shows.
   Works in the browser (window.AFFL) and in node (module.exports) so the numbers can be checked. */
(function (root) {
  const ROUND = { 1: 'Wild Card', 2: 'Quarterfinal', 3: 'Semifinal', 4: 'Championship' };

  function build(raw) {
    const owners = raw.owners.map(([name, nick], id) => ({ id, name, nick }));
    const games = raw.games.map((g, i) => ({
      i, y: g[0], type: ['reg', 'po', 'cons'][g[1]], wk: g[2],
      w: g[3], wt: g[4], ws: g[5], l: g[6], lt: g[7], ls: g[8], tie: g[5] === g[8],
    }));
    games.forEach(g => { g.margin = +(g.ws - g.ls).toFixed(1); g.total = +(g.ws + g.ls).toFixed(1); g.label = label(g); });
    // games the league marks with an asterisk
    const TANKED = [{ y: 2023, type: 'po', wk: 2, name: 'Matthew Hennessey' }];
    TANKED.forEach(t => { const o = owners.findIndex(x => x.name === t.name); games.filter(g => g.y === t.y && g.type === t.type && g.wk === t.wk && (g.w === o || g.l === o)).forEach(g => { g.tank = o; }); });
    // a tied playoff game still sends someone through: count it as a win for whoever played the next round (as the record book does)
    games.forEach(g => {
      if (!(g.tie && g.type === 'po')) return;
      const played = o => games.some(x => x.y === g.y && x.type === 'po' && x.wk === g.wk + 1 && (x.w === o || x.l === o));
      const aw = played(g.w), bl = played(g.l);
      if (aw && !bl) g.tb = g.w;
      else if (bl && !aw) { g.tb = g.l; [g.w, g.wt, g.l, g.lt] = [g.l, g.lt, g.w, g.wt]; }
    });
    const seasons = raw.seasons.map(s => ({
      y: s[0], o: s[1], seed: s[2], fin: s[3], team: s[4], W: s[5], L: s[6], T: s[7], PF: s[8], PA: s[9], moves: s[10], n: s[11], clinch: s[12] == null ? null : s[12],
    }));
    seasons.forEach(s => { s.G = s.W + s.L + s.T; s.pct = (s.W + s.T / 2) / s.G; s.ppg = s.PF / s.G; s.papg = s.PA / s.G; });
    const years = [...new Set(seasons.map(s => s.y))].sort((a, b) => a - b);
    const lastYear = years[years.length - 1];
    // seasons whose playoffs are finished (every team has a final finish)
    const doneYears = years.filter(y => seasons.filter(s => s.y === y).every(s => s.fin != null));
    const liveYear = doneYears.length < years.length ? years.find(y => !doneYears.includes(y)) : null;

    // owner-perspective game rows
    const rows = [];
    games.forEach(g => {
      const r = g.tie && g.tb == null ? ['T', 'T'] : ['W', 'L'];
      rows.push({ g, y: g.y, type: g.type, wk: g.wk, o: g.w, opp: g.l, pf: g.ws, pa: g.ls, res: r[0], team: g.wt, oppTeam: g.lt });
      rows.push({ g, y: g.y, type: g.type, wk: g.wk, o: g.l, opp: g.w, pf: g.ls, pa: g.ws, res: r[1], team: g.lt, oppTeam: g.wt });
    });

    // ----- weekly context (regular season): league average, all-play, weekly high/low
    const weeks = new Map();
    rows.filter(r => r.type === 'reg').forEach(r => {
      const k = r.y + '-' + r.wk;
      if (!weeks.has(k)) weeks.set(k, []);
      weeks.get(k).push(r);
    });
    weeks.forEach(list => {
      const avg = list.reduce((a, r) => a + r.pf, 0) / list.length;
      const max = Math.max(...list.map(r => r.pf)), min = Math.min(...list.map(r => r.pf));
      list.forEach(r => {
        let apw = 0, apl = 0, apt = 0;
        list.forEach(x => { if (x === r) return; if (r.pf > x.pf) apw++; else if (r.pf < x.pf) apl++; else apt++; });
        r.apw = apw; r.apl = apl; r.apt = apt; r.wkAvg = avg; r.vsAvg = r.pf - avg; r.ratio = r.pf / avg;
        r.wkHigh = r.pf === max; r.wkLow = r.pf === min;
      });
    });

    // ----- per owner-season derived (all-play / luck)
    const sKey = (y, o) => y + '-' + o;
    const seasonMap = new Map(seasons.map(s => [sKey(s.y, s.o), s]));
    seasons.forEach(s => { s.apw = 0; s.apl = 0; s.apt = 0; s.highs = 0; s.lows = 0; s.po = { W: 0, L: 0, T: 0, PF: 0, PA: 0 }; });
    rows.forEach(r => {
      const s = seasonMap.get(sKey(r.y, r.o)); if (!s) return;
      if (r.type === 'reg') { s.apw += r.apw; s.apl += r.apl; s.apt += r.apt; if (r.wkHigh) s.highs++; if (r.wkLow) s.lows++; }
      if (r.type === 'po') { s.po[r.res]++; s.po.PF += r.pf; s.po.PA += r.pa; }
    });
    const leaguePPG = {};
    years.forEach(y => {
      const ss = seasons.filter(s => s.y === y);
      leaguePPG[y] = ss.reduce((a, s) => a + s.PF, 0) / ss.reduce((a, s) => a + s.G, 0);
      const maxPF = Math.max(...ss.map(s => s.PF));
      ss.forEach(s => { s.pfLeader = s.PF === maxPF; });
    });
    seasons.forEach(s => {
      s.apPct = (s.apw + s.apt / 2) / (s.apw + s.apl + s.apt);
      s.xW = s.apPct * s.G;
      s.luck = (s.W + s.T / 2) - s.xW;
      s.ppgPlus = s.ppg - leaguePPG[s.y];
      s.done = s.fin != null;   // false while that season's playoffs are still being played
      s.champ = s.fin === 1; s.runnerUp = s.fin === 2; s.last = s.done && s.fin === s.n;
      // a playoff trip counts once the berth is clinched, before any playoff game is played
      s.madePO = s.po.W + s.po.L + s.po.T > 0 || s.clinch === 'bye' || s.clinch === 'po';
    });

    // ----- champions + finals
    const finals = games.filter(g => g.type === 'po' && g.wk === 4).sort((a, b) => a.y - b.y);
    const champs = doneYears.map(y => {
      const s = seasons.find(x => x.y === y && x.fin === 1);
      const f = finals.find(g => g.y === y);
      const ru = seasons.find(x => x.y === y && x.fin === 2);
      const last = seasons.find(x => x.y === y && x.fin === x.n);
      const top = seasons.find(x => x.y === y && x.seed === 1);
      return { y, o: s.o, team: s.team, seed: s.seed, rec: rec(s), final: f, ru: ru && ru.o, last: last && last.o, top: top && top.o, s };
    });

    // ----- career aggregates
    const career = owners.map(o => {
      const ss = seasons.filter(s => s.o === o.id).sort((a, b) => a.y - b.y);
      const c = { o: o.id, seasons: ss, n: ss.length, first: ss[0].y, last: ss[ss.length - 1].y, active: ss.some(s => s.y === lastYear) };
      ['W', 'L', 'T', 'PF', 'PA', 'apw', 'apl', 'apt', 'highs', 'lows'].forEach(k => { c[k] = ss.reduce((a, s) => a + s[k], 0); });
      c.G = c.W + c.L + c.T; c.pct = (c.W + c.T / 2) / c.G; c.ppg = c.PF / c.G; c.papg = c.PA / c.G; c.diff = c.PF - c.PA;
      c.apPct = (c.apw + c.apt / 2) / (c.apw + c.apl + c.apt);
      c.luck = ss.reduce((a, s) => a + s.luck, 0);
      c.ppgPlus = ss.reduce((a, s) => a + s.ppgPlus * s.G, 0) / c.G;
      c.titles = ss.filter(s => s.champ).map(s => s.y);
      c.runnerUps = ss.filter(s => s.runnerUp).map(s => s.y);
      c.lasts = ss.filter(s => s.last).map(s => s.y);
      c.topSeeds = ss.filter(s => s.seed === 1).map(s => s.y);
      c.pfCrowns = ss.filter(s => s.pfLeader).map(s => s.y);
      c.poApps = ss.filter(s => s.madePO).length;
      c.po = { W: 0, L: 0, T: 0, PF: 0, PA: 0 };
      ss.forEach(s => ['W', 'L', 'T', 'PF', 'PA'].forEach(k => { c.po[k] += s.po[k]; }));
      c.po.G = c.po.W + c.po.L + c.po.T; c.po.pct = c.po.G ? (c.po.W + c.po.T / 2) / c.po.G : null;
      c.po.ppg = c.po.G ? c.po.PF / c.po.G : null;
      c.finals = finals.filter(g => g.w === o.id || g.l === o.id).length;
      const fs = ss.filter(s => s.fin != null);
      c.nDone = fs.length;
      c.avgFin = fs.length ? fs.reduce((a, s) => a + s.fin, 0) / fs.length : null;
      c.bestFin = fs.length ? Math.min(...fs.map(s => s.fin)) : null;
      c.worstFin = fs.length ? Math.max(...fs.map(s => s.fin)) : null;
      c.avgSeed = ss.reduce((a, s) => a + s.seed, 0) / c.n;
      c.teams = ss.map(s => ({ y: s.y, team: s.team }));
      return c;
    });

    // ----- head to head (regular + playoff by default; consolation optional)
    function h2h(opts) {
      const inc = t => t === 'reg' || t === 'po' || (opts && opts.cons && t === 'cons');
      const m = owners.map(() => owners.map(() => ({ W: 0, L: 0, T: 0, PF: 0, PA: 0, po: 0, games: [] })));
      rows.forEach(r => {
        if (!inc(r.type)) return;
        const c = m[r.o][r.opp]; c[r.res]++; c.PF += r.pf; c.PA += r.pa; if (r.type === 'po') c.po++; c.games.push(r);
      });
      m.forEach(row => row.forEach(c => { c.G = c.W + c.L + c.T; c.pct = c.G ? (c.W + c.T / 2) / c.G : null; }));
      return m;
    }

    // ----- streaks (regular season, chronological, carries across seasons; a tie ends a streak)
    const streaks = { win: [], loss: [] };
    owners.forEach(o => {
      const list = rows.filter(r => r.o === o.id && r.type === 'reg').sort((a, b) => a.y - b.y || a.wk - b.wk);
      let cur = null;
      const close = () => { if (cur && cur.len >= 2) (cur.res === 'W' ? streaks.win : streaks.loss).push(cur); };
      list.forEach(r => {
        if (cur && r.res === cur.res && r.res !== 'T') { cur.len++; cur.end = r; }
        else { close(); cur = r.res === 'T' ? null : { o: o.id, res: r.res, len: 1, start: r, end: r }; }
      });
      close();
      if (cur && cur.end.y === lastYear) cur.active = true; // still running going into next season
    });
    streaks.win.sort((a, b) => b.len - a.len || a.start.y - b.start.y);
    streaks.loss.sort((a, b) => b.len - a.len || a.start.y - b.start.y);

    // ----- per-game record lists
    const scored = rows.filter(r => r.type !== 'cons');
    // full sorted lists are kept too, so a page can filter them (current members only) and still show a top 10
    const recFull = {};
    const topK = (k, arr, f, n = 10) => { recFull[k] = arr.slice().sort(f); return recFull[k].slice(0, n); };
    const gamesNC = games.filter(g => g.type !== 'cons');
    const records = {
      highScore: topK('highScore', scored, (a, b) => b.pf - a.pf),
      lowScore: topK('lowScore', scored, (a, b) => a.pf - b.pf),
      blowout: topK('blowout', gamesNC, (a, b) => b.margin - a.margin),
      closest: topK('closest', gamesNC.filter(g => !g.tie), (a, b) => a.margin - b.margin || b.total - a.total),
      shootout: topK('shootout', gamesNC, (a, b) => b.total - a.total),
      snoozer: topK('snoozer', gamesNC, (a, b) => a.total - b.total),
      badLuckLoss: topK('badLuckLoss', scored.filter(r => r.res === 'L'), (a, b) => b.pf - a.pf),
      ugliestWin: topK('ugliestWin', scored.filter(r => r.res === 'W'), (a, b) => a.pf - b.pf),
      dominant: topK('dominant', rows.filter(r => r.type === 'reg'), (a, b) => b.ratio - a.ratio),
      ties: games.filter(g => g.tie && g.type !== 'cons'),
      seasonBest: topK('seasonBest', seasons, (a, b) => b.pct - a.pct || b.PF - a.PF),
      seasonWorst: topK('seasonWorst', seasons, (a, b) => a.pct - b.pct || a.PF - b.PF),
      seasonPPG: topK('seasonPPG', seasons, (a, b) => b.ppgPlus - a.ppgPlus),
      seasonLowPPG: topK('seasonLowPPG', seasons, (a, b) => a.ppgPlus - b.ppgPlus),
      lucky: topK('lucky', seasons, (a, b) => b.luck - a.luck),
      unlucky: topK('unlucky', seasons, (a, b) => a.luck - b.luck),
      streaks, full: recFull,
    };

    // ===== deep dives =====
    const regRows = rows.filter(r => r.type === 'reg');
    const byYWO = new Map(regRows.map(r => [r.y + '-' + r.wk + '-' + r.o, r]));

    // What-if: team a playing team b's schedule (when b's opponent is a, a plays b instead)
    function scheduleSwap(y) {
      const ss = seasons.filter(s => s.y === y);
      const ids = ss.map(s => s.o);
      const wks = [...new Set(regRows.filter(r => r.y === y).map(r => r.wk))].sort((a, b) => a - b);
      const m = {};
      ids.forEach(a => {
        m[a] = {};
        ids.forEach(b => {
          const c = { W: 0, L: 0, T: 0 };
          wks.forEach(w => {
            const mine = byYWO.get(y + '-' + w + '-' + a), theirs = byYWO.get(y + '-' + w + '-' + b);
            if (!mine || !theirs) return;
            let oppId = theirs.opp; if (oppId === a) oppId = b;
            const opp = byYWO.get(y + '-' + w + '-' + oppId); if (!opp) return;
            if (mine.pf > opp.pf) c.W++; else if (mine.pf < opp.pf) c.L++; else c.T++;
          });
          c.G = c.W + c.L + c.T; c.pct = c.G ? (c.W + c.T / 2) / c.G : null;
          m[a][b] = c;
        });
      });
      return { ids, m, weeks: wks.length };
    }

    // Standings after each regular-season week (wins, then points for)
    function weeklyRanks(y) {
      const ids = seasons.filter(s => s.y === y).map(s => s.o);
      const wks = [...new Set(regRows.filter(r => r.y === y).map(r => r.wk))].sort((a, b) => a - b);
      const tot = {}; ids.forEach(o => { tot[o] = { w: 0, pf: 0 }; });
      const out = {}; ids.forEach(o => { out[o] = []; });
      wks.forEach(w => {
        ids.forEach(o => { const r = byYWO.get(y + '-' + w + '-' + o); if (r) { tot[o].w += r.res === 'W' ? 1 : r.res === 'T' ? .5 : 0; tot[o].pf += r.pf; } });
        const order = ids.slice().sort((a, b) => tot[b].w - tot[a].w || tot[b].pf - tot[a].pf);
        order.forEach((o, i) => out[o].push({ wk: w, rank: i + 1, w: tot[o].w, pf: tot[o].pf, g: byYWO.get(y + '-' + w + '-' + o) }));
      });
      return { ids, wks, ranks: out };
    }

    // Win% at a given score, from every non-consolation game in a year range
    function winByScore(y0, y1, bin = 5) {
      const rs = rows.filter(r => r.type !== 'cons' && r.y >= y0 && r.y <= y1);
      const bins = d3range(0, 240, bin).map(b => ({ lo: b, hi: b + bin, W: 0, L: 0, T: 0 }));
      rs.forEach(r => { const b = bins[Math.floor(r.pf / bin)]; if (b) b[r.res]++; });
      bins.forEach(b => { b.n = b.W + b.L + b.T; b.pct = b.n ? (b.W + b.T / 2) / b.n : null; });
      return { rows: rs, bins: bins.filter(b => b.n > 0) };
    }

    // Consistency: average and spread of weekly score vs that week's league average
    const volatility = career.map(c => {
      const v = regRows.filter(r => r.o === c.o).map(r => r.vsAvg);
      const mean = v.reduce((a, x) => a + x, 0) / v.length;
      const sd = Math.sqrt(v.reduce((a, x) => a + (x - mean) ** 2, 0) / (v.length - 1));
      const sorted = v.slice().sort((a, b) => a - b);
      return { o: c.o, n: c.n, games: v.length, mean, sd, p10: sorted[Math.floor(v.length * .1)], p90: sorted[Math.floor(v.length * .9)] };
    });

    // Record in games decided by fewer than th points (regular season + playoffs; ties count)
    function closeGames(th) {
      return career.map(c => {
        const rs = rows.filter(r => r.o === c.o && r.type !== 'cons' && Math.abs(r.pf - r.pa) < th);
        const W = rs.filter(r => r.res === 'W').length, L = rs.filter(r => r.res === 'L').length, T = rs.filter(r => r.res === 'T').length;
        return { o: c.o, n: c.n, W, L, T, G: W + L + T, pct: W + L + T ? (W + T / 2) / (W + L + T) : null, rows: rs };
      });
    }

    // Cumulative regular-season wins after each season
    const winsRace = career.map(c => {
      let t = 0; const pts = [];
      years.forEach(y => { const s = seasonMap.get(sKey(y, c.o)); if (s) { t += s.W; pts.push({ y, total: t, s }); } });
      return { o: c.o, pts };
    });

    // What each regular-season seed turned into
    const seedOutcomes = d3range(1, 15).map(seed => {
      const ss = seasons.filter(s => s.seed === seed && s.done);
      return { seed, n: ss.length, titles: ss.filter(s => s.champ).length, finals: ss.filter(s => s.fin <= 2).length,
        avgFin: ss.length ? ss.reduce((a, s) => a + s.fin, 0) / ss.length : null, lasts: ss.filter(s => s.last).length, list: ss };
    }).filter(x => x.n > 0);

    // Roster moves vs results, for the seasons where moves were recorded
    const movesSeasons = seasons.filter(s => s.moves != null);
    const corr = (xs, ys) => { const n = xs.length, mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n;
      let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
      return sxy / Math.sqrt(sxx * syy); };
    const moves = { seasons: movesSeasons, years: [...new Set(movesSeasons.map(s => s.y))].sort((a, b) => a - b),
      rPct: corr(movesSeasons.map(s => s.moves), movesSeasons.map(s => s.pct)),
      rPPG: corr(movesSeasons.map(s => s.moves), movesSeasons.map(s => s.ppgPlus)) };

    // Every non-consolation game for one manager, in order, scored against that season's league average
    function gameLog(o) {
      return rows.filter(r => r.o === o && r.type !== 'cons')
        .sort((a, b) => a.y - b.y || (a.type === 'reg' ? a.wk : 20 + a.wk) - (b.type === 'reg' ? b.wk : 20 + b.wk))
        .map(r => ({ r, rel: r.pf - leaguePPG[r.y] }));
    }

    // ===== awards: one row per season; ties share an award =====
    const allMax = (arr, f) => { const m = Math.max(...arr.map(f)); return arr.filter(x => f(x) === m); };
    const awards = years.map(y => {
      const ss = seasons.filter(s => s.y === y);
      const rs = rows.filter(r => r.y === y && r.type !== 'cons');
      const gs = games.filter(g => g.y === y && g.type !== 'cons');
      const ch = champs.find(c => c.y === y);
      return {
        y, pending: !ch,
        champ: ch ? [ch.o] : [], runnerUp: ch ? [ch.ru] : [], topSeed: ss.filter(s => s.seed === 1).map(s => s.o), last: ch ? [ch.last] : [],
        pfLeader: allMax(ss, s => s.PF).map(s => s.o),
        bestTeam: allMax(ss, s => s.apPct).map(s => s.o),
        lucky: allMax(ss, s => s.luck).map(s => s.o),
        unlucky: allMax(ss, s => -s.luck).map(s => s.o),
        highGame: allMax(rs, r => r.pf), lowGame: allMax(rs, r => -r.pf),
        blowout: allMax(gs, g => g.margin), heartbreak: allMax(rs.filter(r => r.res === 'L'), r => r.pf),
        ss,
      };
    });

    // ===== week-number splits =====
    const weekNums = [...new Set(regRows.map(r => r.wk))].sort((a, b) => a - b);
    const byWeekNum = weekNums.map(w => { const rs = regRows.filter(r => r.wk === w); return { wk: w, n: rs.length, avg: rs.reduce((a, r) => a + r.pf, 0) / rs.length, avgRel: rs.reduce((a, r) => a + r.vsAvg, 0) / rs.length }; });
    const recOf = rs => { const W = rs.filter(r => r.res === 'W').length, L = rs.filter(r => r.res === 'L').length, T = rs.filter(r => r.res === 'T').length; const G = W + L + T; return { W, L, T, G, pct: G ? (W + T / 2) / G : null }; };
    const halves = career.map(c => {
      const rs = regRows.filter(r => r.o === c.o);
      return { o: c.o, n: c.n, early: recOf(rs.filter(r => r.wk <= 6)), late: recOf(rs.filter(r => r.wk >= 7)) };
    });
    const weekGrid = career.map(c => ({ o: c.o, n: c.n, cells: weekNums.map(w => ({ wk: w, ...recOf(regRows.filter(r => r.o === c.o && r.wk === w)) })) }));
    // what a start after N weeks turned into
    function startAfter(nw) {
      const groups = new Map();
      seasons.filter(s => s.done).forEach(s => {
        const rs = regRows.filter(r => r.y === s.y && r.o === s.o && r.wk <= nw);
        if (rs.length !== nw) return;
        const W = rs.filter(r => r.res === 'W').length, L = rs.filter(r => r.res === 'L').length, T = rs.filter(r => r.res === 'T').length;
        const k = W + '-' + L + (T ? '-' + T : '');
        if (!groups.has(k)) groups.set(k, { k, W, L, T, list: [] });
        groups.get(k).list.push(s);
      });
      return [...groups.values()].map(g => ({ ...g, n: g.list.length, titles: g.list.filter(s => s.champ).length, lasts: g.list.filter(s => s.last).length,
        avgFin: g.list.reduce((a, s) => a + s.fin, 0) / g.list.length, topHalf: g.list.filter(s => s.fin <= s.n / 2).length / g.list.length }))
        .sort((a, b) => (b.W + b.T / 2) - (a.W + a.T / 2) || b.W - a.W);
    }

    // ===== season-by-season metrics for the rankings =====
    // weekly median score (regular season), for lucky wins and unlucky losses
    weeks.forEach(list => { const v = list.map(r => r.pf).sort((a, b) => a - b), n = v.length; const med = n % 2 ? v[(n - 1) / 2] : (v[n / 2 - 1] + v[n / 2]) / 2; list.forEach(r => { r.wkMed = med; }); });
    // every regular-season score of a year: a playoff score is judged by the share of these it beats (ties half)
    const regScores = {}; years.forEach(y => { regScores[y] = regRows.filter(r => r.y === y).map(r => r.pf); });
    const beatShare = (y, v) => { const a = regScores[y]; let w = 0; a.forEach(x => { if (v > x) w++; else if (v === x) w += .5; }); return w / a.length; };
    const resVal = r => r.res === 'W' ? 1 : r.res === 'T' ? .5 : 0;
    seasons.forEach(s => {
      const rs = regRows.filter(r => r.y === s.y && r.o === s.o).sort((a, b) => a.wk - b.wk);
      s.early = recOf(rs.filter(r => r.wk <= 6)); s.late = recOf(rs.filter(r => r.wk >= 7));
      s.luckyWins = rs.filter(r => r.res === 'W' && r.pf < r.wkMed);
      s.unluckyLosses = rs.filter(r => r.res === 'L' && r.pf > r.wkMed);
      s.bestWeek = rs.slice().sort((a, b) => b.pf - a.pf || a.wk - b.wk)[0];
      s.poGames = rows.filter(r => r.y === s.y && r.o === s.o && r.type === 'po').sort((a, b) => a.wk - b.wk).map(r => ({ r, pwin: beatShare(s.y, r.pf) }));
      s.poLuck = s.poGames.reduce((a, p) => a + resVal(p.r) - p.pwin, 0);
      s.luckAll = s.luck + s.poLuck;
      const last = s.poGames[s.poGames.length - 1];
      // playoff band: 5 champion, 4 lost the final, 3 semifinal, 2 quarterfinal, 1 wild card, 0 missed
      s.band = !s.done ? null : !last ? 0 : last.r.wk === 4 ? (last.r.res === 'W' ? 5 : 4) : last.r.wk;
      s.exit = last && !(last.r.wk === 4 && last.r.res === 'W') && s.done ? last.r : null;
      s.ppgRatio = s.ppg / leaguePPG[s.y];
      s.diffRel = (s.PF - s.PA) / s.G / leaguePPG[s.y];
      s.poPpgRatio = s.poGames.length ? s.poGames.reduce((a, p) => a + p.r.pf, 0) / s.poGames.length / leaguePPG[s.y] : null;
    });
    // percentile of v among vals (0 worst, 1 best; ties share the midpoint)
    const pctile = (vals, v) => { let lo = 0, eq = 0; vals.forEach(x => { if (x < v) lo++; else if (x === v) eq++; }); return vals.length > 1 ? (lo + (eq - 1) / 2) / (vals.length - 1) : .5; };
    const BAND_PTS = [0, .1, .25, .4, .55, 1];
    const SCORE_W = { ap: .18, ppg: .14, pct: .12, diff: .04, late: .04, result: .40, poPpg: .08 };
    const REG_W = { ap: .30, ppg: .25, pct: .30, diff: .08, late: .07 };
    const doneS = seasons.filter(s => s.done);
    const col = (ss, f) => ss.map(f);
    const pools = { ap: col(doneS, s => s.apPct), ppg: col(doneS, s => s.ppgRatio), pct: col(doneS, s => s.pct), diff: col(doneS, s => s.diffRel), late: col(doneS, s => s.late.pct), poPpg: col(doneS.filter(s => s.poPpgRatio != null), s => s.poPpgRatio) };
    const poolsAll = { ap: col(seasons, s => s.apPct), ppg: col(seasons, s => s.ppgRatio), pct: col(seasons, s => s.pct), diff: col(seasons, s => s.diffRel), late: col(seasons, s => s.late.pct) };
    seasons.forEach(s => {
      // regular-season score: every season, live one included
      const rp = { ap: pctile(poolsAll.ap, s.apPct), ppg: pctile(poolsAll.ppg, s.ppgRatio), pct: pctile(poolsAll.pct, s.pct), diff: pctile(poolsAll.diff, s.diffRel), late: pctile(poolsAll.late, s.late.pct) };
      s.regScore = 100 * Object.keys(REG_W).reduce((a, k) => a + REG_W[k] * rp[k], 0);
      if (!s.done) { s.score = null; s.parts = null; return; }
      const p = { ap: pctile(pools.ap, s.apPct), ppg: pctile(pools.ppg, s.ppgRatio), pct: pctile(pools.pct, s.pct), diff: pctile(pools.diff, s.diffRel), late: pctile(pools.late, s.late.pct),
        result: BAND_PTS[s.band], poPpg: s.poPpgRatio == null ? 0 : pctile(pools.poPpg, s.poPpgRatio) };
      s.parts = p;
      s.score = 100 * Object.keys(SCORE_W).reduce((a, k) => a + SCORE_W[k] * p[k], 0);
    });
    const desc = f => (a, b) => f(b) - f(a) || a.y - b.y || a.o - b.o, asc = f => (a, b) => f(a) - f(b) || a.y - b.y || a.o - b.o;
    const rFull = {};
    const rankings = {
      best: (rFull.best = doneS.slice().sort(desc(s => s.score))).slice(0, 25),
      bestReg: (rFull.bestReg = seasons.slice().sort(desc(s => s.regScore))).slice(0, 25),
      luckyReg: (rFull.luckyReg = seasons.slice().sort(desc(s => s.luck))).slice(0, 25),
      unluckyReg: (rFull.unluckyReg = seasons.slice().sort(asc(s => s.luck))).slice(0, 25),
      luckyAll: (rFull.luckyAll = doneS.slice().sort(desc(s => s.luckAll))).slice(0, 25),
      unluckyAll: (rFull.unluckyAll = doneS.slice().sort(asc(s => s.luckAll))).slice(0, 25),
      bestChamps: (rFull.bestChamps = doneS.filter(s => s.champ).sort(desc(s => s.score))).slice(0, 10),
      bestNonChamps: (rFull.bestNonChamps = doneS.filter(s => !s.champ).sort(desc(s => s.score))).slice(0, 10),
      luckyRuns: (rFull.luckyRuns = doneS.filter(s => s.poGames.length).sort(desc(s => s.poLuck))).slice(0, 10),
      unluckyExits: (rFull.unluckyExits = doneS.filter(s => s.exit).sort(asc(s => s.poLuck))).slice(0, 10),
      full: rFull, SCORE_W, REG_W, BAND_PTS,
    };
    // ===== every title run, ranked: percentiles among champions only =====
    const TITLE_W = { ap: .18, ppg: .14, pct: .10, diff: .05, late: .05, poPpg: .16, poMargin: .16, earned: .10, seed: .06 };
    const champS = doneS.filter(s => s.champ);
    champS.forEach(s => { const pg = s.poGames; s.poMarginRel = pg.reduce((a, p) => a + p.r.pf - p.r.pa, 0) / pg.length / leaguePPG[s.y]; });
    const cp = k => champS.map(s => k(s));
    const cpools = { ap: cp(s => s.apPct), ppg: cp(s => s.ppgRatio), pct: cp(s => s.pct), diff: cp(s => s.diffRel), late: cp(s => s.late.pct), poPpg: cp(s => s.poPpgRatio), poMargin: cp(s => s.poMarginRel), earned: cp(s => -s.poLuck / s.poGames.length), seed: cp(s => -s.seed) };
    champS.forEach(s => {
      const v = { ap: s.apPct, ppg: s.ppgRatio, pct: s.pct, diff: s.diffRel, late: s.late.pct, poPpg: s.poPpgRatio, poMargin: s.poMarginRel, earned: -s.poLuck / s.poGames.length, seed: -s.seed };
      s.titleParts = {}; Object.keys(TITLE_W).forEach(k => { s.titleParts[k] = pctile(cpools[k], v[k]); });
      s.titleScore = 100 * Object.keys(TITLE_W).reduce((a, k) => a + TITLE_W[k] * s.titleParts[k], 0);
    });
    rankings.allChamps = champS.slice().sort(desc(s => s.titleScore)); rankings.TITLE_W = TITLE_W;
    career.forEach(c => { c.poLuck = c.seasons.reduce((a, s) => a + s.poLuck, 0); const sc = c.seasons.filter(s => s.done); c.avgScore = sc.length ? sc.reduce((a, s) => a + s.score, 0) / sc.length : null; c.bestScore = sc.length ? Math.max(...sc.map(s => s.score)) : null; });

    // ===== Elo power ratings: every regular-season and playoff game in order; K 24; each new season starts a quarter of the way back to 1500 =====
    const ELO_K = 24, ELO_KEEP = .75;
    const eloOrd = g => g.type === 'reg' ? g.wk : 20 + g.wk;
    const eloGames = games.filter(g => g.type !== 'cons').sort((a, b) => a.y - b.y || eloOrd(a) - eloOrd(b) || a.i - b.i);
    const rating = owners.map(() => 1500), eloHist = owners.map(() => []);
    let eloYear = null;
    eloGames.forEach(g => {
      if (g.y !== eloYear) { eloYear = g.y; rating.forEach((r, i) => { rating[i] = 1500 + ELO_KEEP * (r - 1500); }); }
      const ra = rating[g.w], rb = rating[g.l];
      const ea = 1 / (1 + Math.pow(10, (rb - ra) / 400));
      const sa = g.tie && g.tb == null ? .5 : 1;
      rating[g.w] = ra + ELO_K * (sa - ea); rating[g.l] = rb + ELO_K * ((1 - sa) - (1 - ea));
      eloHist[g.w].push({ g, y: g.y, r: rating[g.w], d: rating[g.w] - ra }); eloHist[g.l].push({ g, y: g.y, r: rating[g.l], d: rating[g.l] - rb });
    });
    const elo = owners.map(o => {
      const h = eloHist[o.id]; const pk = h.reduce((a, x) => x.r > a.r ? x : a, h[0]), lw = h.reduce((a, x) => x.r < a.r ? x : a, h[0]);
      const ends = years.map(y => { const e = h.filter(x => x.y === y); return e.length ? { y, r: e[e.length - 1].r } : null; }).filter(Boolean);
      return { o: o.id, hist: h, current: h[h.length - 1].r, peak: pk, low: lw, ends };
    });
    career.forEach(c => { const e = elo[c.o]; c.elo = e.current; c.eloPeak = e.peak.r; });

    // ===== live playoff odds: exact bracket math, each game a normal model of the two teams' live-season scores =====
    const erf = x => { const t = 1 / (1 + .3275911 * Math.abs(x)); const y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - .284496736) * t + .254829592) * t * Math.exp(-x * x); return x >= 0 ? y : -y; };
    const Phi = z => .5 * (1 + erf(z / Math.SQRT2));
    const odds = (() => {
      if (!liveYear) return null;
      const ls = seasons.filter(s => s.y === liveYear), seedOf = {};
      ls.forEach(s => { seedOf[s.seed] = s.o; });
      if (ls.length !== 12 || ls.filter(s => s.clinch === 'bye' || s.clinch === 'po').length !== 10) return null;   // 10-team bracket only
      const st = {};
      ls.forEach(s => { const v = regRows.filter(r => r.y === liveYear && r.o === s.o).map(r => r.pf), n = v.length, mu = v.reduce((a, b) => a + b, 0) / n;
        st[s.o] = { mu, sd: Math.sqrt(v.reduce((a, x) => a + (x - mu) * (x - mu), 0) / (n - 1)) }; });
      const pWin = (a, b) => Phi((st[a].mu - st[b].mu) / Math.sqrt(st[a].sd ** 2 + st[b].sd ** 2));
      const played = games.filter(g => g.y === liveYear && g.type === 'po');
      const play = (A, B, wk) => { const out = {};
        Object.entries(A).forEach(([a, pa]) => Object.entries(B).forEach(([b, pb]) => { a = +a; b = +b;
          const g = played.find(x => x.wk === wk && ((x.w === a && x.l === b) || (x.w === b && x.l === a)));
          const pa_ = g ? (g.w === a ? 1 : 0) : pWin(a, b);
          out[a] = (out[a] || 0) + pa * pb * pa_; out[b] = (out[b] || 0) + pa * pb * (1 - pa_); }));
        return out; };
      const one = sd => ({ [seedOf[sd]]: 1 });
      const wc1 = play(one(7), one(10), 1), wc2 = play(one(8), one(9), 1);
      const q1 = play(one(1), wc2, 2), q2 = play(one(2), wc1, 2), q3 = play(one(3), one(6), 2), q4 = play(one(4), one(5), 2);
      const s1 = play(q1, q4, 3), s2 = play(q2, q3, 3), f = play(s1, s2, 4);
      const reach = (...ds) => o => ds.reduce((a, d) => a + (d[o] || 0), 0);
      const qf = reach(wc1, wc2), sf = reach(q1, q2, q3, q4), fi = reach(s1, s2), ti = reach(f);
      const teams = ls.filter(s => s.seed <= 10).map(s => ({ o: s.o, seed: s.seed, mu: st[s.o].mu, sd: st[s.o].sd, qf: s.seed <= 6 ? 1 : qf(s.o), sf: sf(s.o), final: fi(s.o), title: ti(s.o) }))
        .sort((a, b) => b.title - a.title || a.seed - b.seed);
      return { y: liveYear, teams, pWin, played: played.length };
    })();

    // ===== time machine: era-adjusted regular-season scores, every score of one season against every score of another =====
    const allRegAvg = regRows.reduce((a, r) => a + r.pf, 0) / regRows.length;
    const eraScores = s => regRows.filter(r => r.y === s.y && r.o === s.o).sort((a, b) => a.wk - b.wk).map(r => r.pf * allRegAvg / leaguePPG[s.y]);
    const timeMachine = (sa, sb) => { const A = eraScores(sa), B = eraScores(sb); let w = 0, t = 0;
      A.forEach(x => B.forEach(y => { if (Math.abs(x - y) < 1e-9) t++; else if (x > y) w++; }));
      const n = A.length * B.length; return { p: (w + t / 2) / n, A, B, avgA: A.reduce((a, b) => a + b, 0) / A.length, avgB: B.reduce((a, b) => a + b, 0) / B.length }; };

    // ===== playoff streaks and droughts (a manager's consecutive seasons in the league; clinched berths count) =====
    const runsOf = (ss, test) => { const out = []; let cur = null;
      ss.forEach((s, i) => { const ok = test(s), cont = i && s.y === ss[i - 1].y + 1;
        if (ok && cur && cont) { cur.end = s.y; cur.len++; } else if (ok) { cur = { start: s.y, end: s.y, len: 1 }; out.push(cur); } else cur = null; });
      return out; };
    const poStreaks = { po: [], miss: [] };
    career.forEach(c => {
      const ss = c.seasons.slice().sort((a, b) => a.y - b.y), last = ss[ss.length - 1];
      runsOf(ss, s => s.madePO).forEach(r => poStreaks.po.push({ o: c.o, ...r, active: r.end === last.y && c.active }));
      runsOf(ss.filter(s => s.done || s.clinch === 'out'), s => !s.madePO).forEach(r => poStreaks.miss.push({ o: c.o, ...r, active: r.end === last.y && c.active }));
      const lt = c.titles.length ? c.titles[c.titles.length - 1] : null;
      c.titleDrought = c.active ? ss.filter(s => s.done && (lt == null || s.y > lt)).length : null;
    });
    const byLen = (a, b) => b.len - a.len || b.end - a.end || a.o - b.o;
    poStreaks.po.sort(byLen); poStreaks.miss.sort(byLen);
    const droughts = career.filter(c => c.active).map(c => ({ o: c.o, n: c.titleDrought, last: c.titles.length ? c.titles[c.titles.length - 1] : null })).sort((a, b) => b.n - a.n || a.o - b.o);

    // ===== Legacy Score: a Hall of Fame style point total over completed seasons =====
    const LEGACY = { band: [0, 1, 2, 3.5, 6, 18], topSeed: 1.5, pfCrown: 1.5, apPer: 8 };
    career.forEach(c => {
      const ds = c.seasons.filter(s => s.done);
      const parts = { result: ds.reduce((a, s) => a + LEGACY.band[s.band], 0), seeds: LEGACY.topSeed * ds.filter(s => s.seed === 1).length,
        crowns: LEGACY.pfCrown * ds.filter(s => s.pfLeader).length, reg: ds.reduce((a, s) => a + LEGACY.apPer * (s.apPct - .5), 0) };
      c.legacyParts = parts; c.legacy = parts.result + parts.seeds + parts.crowns + parts.reg; c.legacyPer = ds.length ? c.legacy / ds.length : null; c.doneN = ds.length;
    });
    const legacy = career.filter(c => c.doneN).slice().sort((a, b) => b.legacy - a.legacy || a.o - b.o);

    // ===== rivalries ranked: 10+ meetings (regular season and playoffs) =====
    const H0 = h2h();
    const pairs = [];
    owners.forEach(a => owners.forEach(b => { if (a.id < b.id && H0[a.id][b.id].G >= 10) pairs.push({ a: a.id, b: b.id, c: H0[a.id][b.id] }); }));
    pairs.forEach(p => {
      const gs = p.c.games.slice().sort((x, y) => x.y - y.y || (x.type === 'reg' ? x.wk : 20 + x.wk) - (y.type === 'reg' ? y.wk : 20 + y.wk));
      p.gs = gs; p.close = gs.filter(r => Math.abs(r.pf - r.pa) <= 10).length / gs.length; p.even = 1 - Math.abs(p.c.W - p.c.L) / p.c.G;
      p.finals = gs.filter(r => r.type === 'po' && r.wk === 4);
      // longest run of wins by one side inside the series (a tie ends it)
      let best = { len: 0 }, cur = null;
      gs.forEach(r => { if (r.res === 'T') { cur = null; return; } const who = r.res === 'W' ? p.a : p.b; if (cur && cur.who === who) { cur.len++; cur.end = r; } else { cur = { who, len: 1, start: r, end: r }; } if (cur.len > best.len) best = { ...cur }; });
      p.run = best;
      p.bigA = gs.filter(r => r.res === 'W').sort((x, y) => (y.pf - y.pa) - (x.pf - x.pa))[0] || null;
      p.bigB = gs.filter(r => r.res === 'L').sort((x, y) => (y.pa - y.pf) - (x.pa - x.pf))[0] || null;
      p.closest = gs.slice().sort((x, y) => Math.abs(x.pf - x.pa) - Math.abs(y.pf - y.pa) || x.y - y.y)[0];
    });
    const rp = { G: pairs.map(p => p.c.G), even: pairs.map(p => p.even), po: pairs.map(p => p.c.po), close: pairs.map(p => p.close) };
    const RIV_W = { G: .35, even: .25, po: .20, close: .20 };
    pairs.forEach(p => { p.parts = { G: pctile(rp.G, p.c.G), even: pctile(rp.even, p.even), po: pctile(rp.po, p.c.po), close: pctile(rp.close, p.close) };
      p.score = 100 * Object.keys(RIV_W).reduce((a, k) => a + RIV_W[k] * p.parts[k], 0); });
    const rivalries = pairs.sort((x, y) => y.score - x.score || x.a - y.a || x.b - y.b);

    // ===== FFPI: all-time all-play. Every weekly score, scaled to its season's scoring level, against every other weekly score in league history =====
    const adjOf = r => Math.round(r.pf * allRegAvg / leaguePPG[r.y] * 1e6) / 1e6;
    const ffRows = rows.filter(r => r.type === 'reg' || r.type === 'po');
    ffRows.forEach(r => { r.adj = adjOf(r); });
    const mkPool = list => { const v = list.map(r => r.adj).sort((a, b) => a - b); return v; };
    const lowerB = (v, x) => { let lo = 0, hi = v.length; while (lo < hi) { const m = (lo + hi) >> 1; if (v[m] < x) lo = m + 1; else hi = m; } return lo; };
    const upperB = (v, x) => { let lo = 0, hi = v.length; while (lo < hi) { const m = (lo + hi) >> 1; if (v[m] <= x) lo = m + 1; else hi = m; } return lo; };
    // share of the other scores in the pool that x beats (ties half; the score itself is left out)
    const shareIn = (v, x) => { const lt = lowerB(v, x), eq = upperB(v, x) - lt; return (lt + (eq - 1) / 2) / (v.length - 1); };
    const poolReg = mkPool(regRows), poolAll = mkPool(ffRows);
    regRows.forEach(r => { r.ff = shareIn(poolReg, r.adj); });
    ffRows.forEach(r => { r.ffAll = shareIn(poolAll, r.adj); });
    const mean = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
    seasons.forEach(s => {
      const rr = regRows.filter(r => r.y === s.y && r.o === s.o), ra = ffRows.filter(r => r.y === s.y && r.o === s.o);
      s.ffpi = 100 * mean(rr.map(r => r.ff)); s.ffpiAll = 100 * mean(ra.map(r => r.ffAll));
      s.ffXW = rr.reduce((a, r) => a + r.ff, 0);   // wins expected against an all-time average opponent
      s.adjPPG = mean(rr.map(r => r.adj));
    });
    career.forEach(c => {
      const rr = regRows.filter(r => r.o === c.o), ra = ffRows.filter(r => r.o === c.o);
      c.ffpi = 100 * mean(rr.map(r => r.ff)); c.ffpiAll = 100 * mean(ra.map(r => r.ffAll)); c.ffWeeks = rr.length; c.ffWeeksAll = ra.length;
      c.ffXW = rr.reduce((a, r) => a + r.ff, 0); c.adjPPG = mean(rr.map(r => r.adj));
      c.ffpiPO = ra.some(r => r.type === 'po') ? 100 * mean(ra.filter(r => r.type === 'po').map(r => r.ffAll)) : null;
      // career-long all-time all-play record: every one of your scores against every other score in league history
      c.ffRec = rr.reduce((a, r) => { const lt = lowerB(poolReg, r.adj), eq = upperB(poolReg, r.adj) - lt - 1; a.W += lt; a.T += eq; a.L += poolReg.length - 1 - lt - eq; return a; }, { W: 0, L: 0, T: 0 });
    });
    const ffpi = { poolN: poolReg.length, poolAllN: poolAll.length, avg: allRegAvg,
      bestAll: regRows.slice().sort((a, b) => b.adj - a.adj || a.y - b.y), worstAll: regRows.slice().sort((a, b) => a.adj - b.adj || a.y - b.y),
      quant: q => poolReg[Math.min(poolReg.length - 1, Math.max(0, Math.round(q * (poolReg.length - 1))))], pool: poolReg, poolAll };
    ffpi.bestWeeks = ffpi.bestAll.slice(0, 25); ffpi.worstWeeks = ffpi.worstAll.slice(0, 25);


    // ===== Superlatives: one data-backed title per category, holder = whoever ranks #1 =====
    const close5 = closeGames(5), firstYear = years[0];
    const supStats = career.map(c => {
      const R = rows.filter(r => r.o === c.o && r.type === 'reg');
      const rec3 = f => { const x = R.filter(f), W = x.filter(r => r.res === 'W').length, L = x.filter(r => r.res === 'L').length, T = x.filter(r => r.res === 'T').length; return { W, L, T, G: W + L + T, pct: W + L + T ? (W + T / 2) / (W + L + T) : null }; };
      const early = rec3(r => r.wk <= 4), mid = rec3(r => r.wk >= 5 && r.wk <= 9), late = rec3(r => r.wk >= 10);
      const adj = R.map(r => r.adj), am = adj.reduce((a, b) => a + b, 0) / adj.length;
      const asd = Math.sqrt(adj.reduce((a, b) => a + (b - am) ** 2, 0) / (adj.length - 1));
      const pf = R.map(r => r.pf), hiAll = Math.max(...rows.filter(r => r.o === c.o && r.type !== 'cons').map(r => r.pf));
      const cl = close5.find(x => x.o === c.o), poG = c.po.W + c.po.L + c.po.T;
      const ss = c.seasons.slice().sort((a, b) => a.y - b.y), lastS = ss[ss.length - 1];
      const semis = ss.filter(x => x.done && x.fin <= 4);
      const stk = poStreaks.po.filter(x => x.o === c.o).reduce((m, x) => Math.max(m, x.len), 0);
      return { o: c.o, n: c.n, G: c.G, pct: c.pct, early, mid, late, fade: early.pct - late.pct,
        thirdsGap: Math.max(early.pct, mid.pct, late.pct) - Math.min(early.pct, mid.pct, late.pct),
        cv: asd / am, hi: Math.max(...pf), lo: Math.min(...pf), range: Math.max(...pf) - Math.min(...pf), hiAll,
        tieRate: c.T / c.G, finals: c.finals, titles: c.titles.length, runnerUps: c.runnerUps.length,
        po: { W: c.po.W, L: c.po.L, T: c.po.T, G: poG, pct: poG ? (c.po.W + c.po.T / 2) / poG : null },
        poApps: c.poApps, poStreak: stk, close: { W: cl.W, L: cl.L, T: cl.T, G: cl.G, pct: cl.pct },
        luck: c.luck, luckPer: c.luck / c.n, ffpi: c.ffpi,
        lowSemiSeed: semis.length ? Math.max(...semis.map(x => x.seed)) : null, lowSemiYear: semis.length ? semis.reduce((a, x) => x.seed > a.seed ? x : a).y : null,
        micDrop: !c.active && lastS.done && lastS.champ ? lastS.y : null,
        debutTitle: ss[0].y > firstYear && ss[0].champ ? ss[0].y : null };
    });
    const SUP = [
      { k: 'resume', v: x => x.pct, ok: () => true },                                   // best career win%, everyone counts
      { k: 'september', v: x => x.fade, ok: x => x.n >= 2 },                            // biggest drop, Weeks 1-4 to Weeks 10+
      { k: 'december', v: x => x.late.pct, ok: x => x.n >= 2 },                         // best Weeks 10+ win%
      { k: 'bridesmaid', v: x => x.finals - x.titles, ok: x => x.titles === 0 && x.finals > 0 },
      { k: 'bigone', v: x => x.hiAll, ok: () => true },                                  // highest single score ever
      { k: 'biggame', v: x => x.po.pct, ok: x => x.po.G >= 5 },
      { k: 'invited', v: x => x.poApps, ok: x => x.finals === 0 },                      // most playoff trips, never in a final
      { k: 'ties', v: x => x.tieRate, ok: x => x.n >= 2 },
      { k: 'january', v: x => x.finals * 1000 + x.po.W, ok: () => true },               // most title games, then playoff wins
      { k: 'cruise', v: x => -x.thirdsGap, ok: x => x.n >= 5 },
      { k: 'cinderella', v: x => x.lowSemiSeed, ok: x => x.lowSemiSeed != null },
      { k: 'micdrop', v: x => x.micDrop, ok: x => x.micDrop != null },
      { k: 'oneanddone', v: x => -x.po.pct, ok: x => x.po.G >= 10 },
      { k: 'boombust', v: x => x.cv, ok: x => x.n >= 5 },
      { k: 'steady', v: x => -x.range, ok: x => x.n >= 3 },
      { k: 'streak', v: x => x.poStreak, ok: () => true },
      { k: 'goneTooSoon', v: x => x.ffpi, ok: x => x.n <= 3 },
      { k: 'rookie', v: x => -x.debutTitle, ok: x => x.debutTitle != null },
      { k: 'horseshoe', v: x => x.luck, ok: () => true },
      { k: 'icewater', v: x => x.close.pct, ok: x => x.close.G >= 10 },
      { k: 'regking', v: x => x.pct, ok: x => x.n >= 2 },
      { k: 'snakebit', v: x => -x.luckPer, ok: x => x.n >= 2 },
    ];
    const superlatives = SUP.map(d => {
      const pool = supStats.filter(d.ok).map(x => ({ x, v: d.v(x) })).sort((a, b) => b.v - a.v || a.x.o - b.x.o);
      const top = pool.length ? pool[0].v : null;
      return { k: d.k, holders: pool.filter(p => Math.abs(p.v - top) < 1e-9).map(p => p.x.o), runnerUp: (r => r ? { o: r.x.o, v: r.v } : null)(pool.find(p => Math.abs(p.v - top) >= 1e-9)), pool: pool.map(p => ({ o: p.x.o, v: p.v })) };
    });
    const supByO = new Map(supStats.map(x => [x.o, x]));

    // ===== THE WIN LINE: the score that should win a week. Three versions of the line:
    //   wk  = that week's median score (beat it and you beat at least half the league that week)
    //   med = that season's median regular-season score (beats half of the season's scores)
    //   avg = that season's average regular-season score
    // Playoff scores have no week median of their own, so they are judged against the season median (wk and med) or season average (avg).
    // A score above the line is a hit (1), exactly on it counts half, below it is a miss. Line wins = hits; line luck = actual wins minus line wins.
    const medOf = v => { const a = v.slice().sort((x, y) => x - y), n = a.length; return n % 2 ? a[(n - 1) / 2] : (a[n / 2 - 1] + a[n / 2]) / 2; };
    const sdOf = a => { if (a.length < 2) return null; const m = a.reduce((x, y) => x + y, 0) / a.length; return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
    const seasonLine = {}; years.forEach(y => { const v = regScores[y]; seasonLine[y] = { med: medOf(v), avg: v.reduce((a, b) => a + b, 0) / v.length, n: v.length }; });
    const LINE_DEFS = ['wk', 'med', 'avg'];
    const lineOf = (r, d) => d === 'avg' ? seasonLine[r.y].avg : (d === 'med' || r.type !== 'reg') ? seasonLine[r.y].med : r.wkMed;
    const hitOf = (r, d) => { const L = lineOf(r, d); return r.pf > L + 1e-9 ? 1 : r.pf < L - 1e-9 ? 0 : .5; };
    const lineStats = (list, d) => {
      const o = { G: list.length, hit: 0, on: 0, miss: 0, W: 0, L: 0, T: 0, hW: 0, hL: 0, hT: 0, mW: 0, mL: 0, mT: 0 };
      list.forEach(r => { const h = hitOf(r, d); o[r.res]++; if (h === 1) { o.hit++; o['h' + r.res]++; } else if (h === 0) { o.miss++; o['m' + r.res]++; } else o.on++; });
      o.rate = o.G ? (o.hit + o.on / 2) / o.G : null; o.lineW = o.hit + o.on / 2; o.actW = o.W + o.T / 2; o.luck = o.actW - o.lineW;
      o.hitPct = o.hit ? (o.hW + o.hT / 2) / o.hit : null; o.missPct = o.miss ? (o.mW + o.mT / 2) / o.miss : null;
      return o;
    };
    const poolRows = { reg: regRows, all: rows.filter(r => r.type === 'reg' || r.type === 'po') };
    const byChrono = (a, b) => a.y - b.y || (a.type === 'reg' ? a.wk : 20 + a.wk) - (b.type === 'reg' ? b.wk : 20 + b.wk);
    const winLine = { seasonLine, defs: LINE_DEFS, lineOf, hitOf, league: {}, byO: {}, bySeason: {}, streaks: {} };
    LINE_DEFS.forEach(d => {
      winLine.league[d] = {}; winLine.byO[d] = {}; winLine.bySeason[d] = {};
      ['reg', 'all'].forEach(p => {
        const pr = poolRows[p];
        winLine.league[d][p] = lineStats(pr, d);
        winLine.byO[d][p] = career.map(c => ({ o: c.o, n: c.n, ...lineStats(pr.filter(r => r.o === c.o), d) }));
        winLine.bySeason[d][p] = seasons.map(s => ({ s, y: s.y, o: s.o, ...lineStats(pr.filter(r => r.y === s.y && r.o === s.o), d) }));
      });
      // longest runs of clearing (and missing) the line, regular season, carried across seasons; a score exactly on the line ends both
      winLine.streaks[d] = career.map(c => {
        const rs = regRows.filter(r => r.o === c.o).sort(byChrono);
        let cur = null; const best = { 1: null, 0: null };
        rs.forEach(r => { const h = hitOf(r, d);
          if (h === .5) { cur = null; return; }
          if (cur && cur.h === h) { cur.len++; cur.end = r; } else cur = { h, len: 1, start: r, end: r };
          if (!best[h] || cur.len > best[h].len) best[h] = { ...cur }; });
        return { o: c.o, hit: best[1], miss: best[0], cur: cur ? { h: cur.h, len: cur.len } : null };
      });
    });

    // ===== STREAKY OR NOT: runs test on each manager's regular-season W/L sequence (ties left out), plus momentum inside a season =====
    const momentum = { W: { W: 0, L: 0, T: 0 }, L: { W: 0, L: 0, T: 0 } };
    const pctOf = x => { const G = x.W + x.L + x.T; return G ? (x.W + x.T / 2) / G : null; };
    const streaky = career.map(c => {
      const rs = regRows.filter(r => r.o === c.o).sort(byChrono);
      const seq = rs.filter(r => r.res !== 'T').map(r => r.res), n = seq.length, nW = seq.filter(x => x === 'W').length, nL = n - nW;
      let runs = 0; seq.forEach((x, i) => { if (!i || x !== seq[i - 1]) runs++; });
      const E = n ? 1 + 2 * nW * nL / n : null, V = n > 1 ? 2 * nW * nL * (2 * nW * nL - n) / (n * n * (n - 1)) : 0;
      const z = V > 0 ? (runs - E) / Math.sqrt(V) : null;
      const aW = { W: 0, L: 0, T: 0 }, aL = { W: 0, L: 0, T: 0 };
      rs.forEach((r, i) => { const p = rs[i - 1]; if (!p || p.y !== r.y || p.res === 'T') return; (p.res === 'W' ? aW : aL)[r.res]++; momentum[p.res][r.res]++; });
      // longest win and losing streaks (a tie ends a streak), and the streak they are on now
      let cur = null, maxW = 0, maxL = 0;
      rs.forEach(r => { if (r.res === 'T') { cur = null; return; } if (cur && cur.res === r.res) cur.len++; else cur = { res: r.res, len: 1 }; if (r.res === 'W') maxW = Math.max(maxW, cur.len); else maxL = Math.max(maxL, cur.len); });
      const lastR = rs[rs.length - 1];
      return { o: c.o, n: c.n, G: n, nW, nL, runs, E, z, afterW: { ...aW, pct: pctOf(aW) }, afterL: { ...aL, pct: pctOf(aL) }, maxW, maxL,
        cur: lastR.res === 'T' ? { res: 'T', len: 1 } : cur, curYear: lastR.y };
    });
    momentum.W.pct = pctOf(momentum.W); momentum.L.pct = pctOf(momentum.L);

    // ===== CONSISTENCY: week to week (score vs that week's league average) and season to season =====
    const consistency = career.map(c => {
      const v = volatility[c.o], ss = c.seasons, ds = ss.filter(s => s.done);
      return { o: c.o, n: c.n, wkSd: v.sd, mean: v.mean, p10: v.p10, p90: v.p90, band: v.p90 - v.p10,
        apSd: ss.length >= 3 ? sdOf(ss.map(s => s.apPct)) : null, finSd: ds.length >= 3 ? sdOf(ds.map(s => s.fin)) : null, ppSd: ss.length >= 3 ? sdOf(ss.map(s => s.ppgPlus)) : null,
        good: ss.filter(s => s.apPct >= .5).length, apMin: Math.min(...ss.map(s => s.apPct)), apMax: Math.max(...ss.map(s => s.apPct)) };
    });

    // ===== TRENDS: league-wide patterns =====
    const meanOf = a => a.length ? a.reduce((x, y) => x + y, 0) / a.length : null;
    const known = seasons.filter(s => s.done || s.clinch != null);   // seasons whose playoff fate is settled
    const rbs = new Map(); regRows.forEach(r => { const k = r.y + '-' + r.o; if (!rbs.has(k)) rbs.set(k, []); rbs.get(k).push(r); });
    const fate = ss => ({ n: ss.length, po: ss.filter(s => s.madePO).length, semis: ss.filter(s => s.band >= 3).length, finals: ss.filter(s => s.band >= 4).length, titles: ss.filter(s => s.champ).length, list: ss });
    const trends = {};
    trends.ppg = years.map(y => ({ y, v: leaguePPG[y] }));
    trends.parity = years.map(y => ({ y, sd: sdOf(seasons.filter(s => s.y === y).map(s => s.pct)) }));
    trends.margin = years.map(y => { const gs = games.filter(g => g.y === y && g.type !== 'cons'); return { y, n: gs.length, avg: meanOf(gs.map(g => g.margin)), close: gs.filter(g => g.margin < 5).length / gs.length, blow: gs.filter(g => g.margin >= 40).length / gs.length }; });
    trends.seedTitles = [...new Set(champs.map(c => c.seed))].sort((a, b) => a - b).map(seed => ({ seed, n: champs.filter(c => c.seed === seed).length, list: champs.filter(c => c.seed === seed) }));
    trends.top1 = fate(seasons.filter(s => s.done && s.seed === 1));
    trends.pfLead = fate(seasons.filter(s => s.done && s.pfLeader));
    trends.apTop = fate(seasons.filter(s => s.done && s.apPct === Math.max(...seasons.filter(x => x.y === s.y).map(x => x.apPct))));
    trends.starts = [[3, 0], [2, 1], [1, 2], [0, 3]].map(([w, l]) => { const list = known.filter(s => { const rs = (rbs.get(s.y + '-' + s.o) || []).filter(r => r.wk <= 3); return rs.length === 3 && rs.filter(r => r.res === 'W').length === w && rs.filter(r => r.res === 'L').length === l; });
      return { k: w + '-' + l, n: list.length, po: list.filter(s => s.madePO).length, titles: list.filter(s => s.champ).length }; });
    const nextOf = s => seasonMap.get(sKey(s.y + 1, s.o));
    const nxKnown = s => { const x = nextOf(s); return x && (x.done || x.clinch != null) ? x : null; };
    const madeBase = known.filter(s => s.madePO && nxKnown(s)), missBase = known.filter(s => !s.madePO && nxKnown(s));
    trends.again = { made: madeBase.length, madeAgain: madeBase.filter(s => nxKnown(s).madePO).length, missed: missBase.length, missThenMade: missBase.filter(s => nxKnown(s).madePO).length };
    const chN = seasons.filter(s => s.champ && nxKnown(s)), lastN = seasons.filter(s => s.last && nxKnown(s));
    const nxDone = list => list.map(nxKnown).filter(x => x.done);
    trends.champNext = { n: chN.length, po: chN.filter(s => nxKnown(s).madePO).length, repeat: chN.filter(s => nxKnown(s).champ).map(s => nxKnown(s)), avgFin: meanOf(nxDone(chN).map(x => x.fin)), nDone: nxDone(chN).length,
      missed: chN.filter(s => !nxKnown(s).madePO).map(s => nxKnown(s)) };
    trends.lastNext = { n: lastN.length, po: lastN.filter(s => nxKnown(s).madePO).length, avgFin: meanOf(nxDone(lastN).map(x => x.fin)), nDone: nxDone(lastN).length,
      best: nxDone(lastN).sort((a, b) => a.fin - b.fin || a.y - b.y)[0] || null, again: lastN.filter(s => nxKnown(s).last).map(s => nxKnown(s)) };
    career.forEach(c => c.seasons.forEach((s, i) => { s.careerN = i + 1; }));
    trends.exp = [[1, 1, 'Year 1'], [2, 2, 'Year 2'], [3, 5, 'Years 3 to 5'], [6, 9, 'Years 6 to 9'], [10, 99, 'Year 10 and up']].map(([a, b, l]) => {
      const ss = seasons.filter(s => s.careerN >= a && s.careerN <= b), kn = ss.filter(s => s.done || s.clinch != null);
      return { l, a, b, n: ss.length, ap: meanOf(ss.map(s => s.apPct)), pct: meanOf(ss.map(s => s.pct)), poRate: kn.length ? kn.filter(s => s.madePO).length / kn.length : null, titles: ss.filter(s => s.champ).length };
    });
    const rook = seasons.filter(s => s.careerN === 1 && s.y > years[0]);
    trends.rookies = { n: rook.length, ap: meanOf(rook.map(s => s.apPct)), po: rook.filter(s => s.madePO).length, known: rook.filter(s => s.done || s.clinch != null).length, titles: rook.filter(s => s.champ), list: rook };
    const poR = rows.filter(r => r.type === 'po'), ownAvg = r => seasonMap.get(sKey(r.y, r.o)).ppg;
    trends.poDrop = { n: poR.length, ratio: meanOf(poR.map(r => r.pf / ownAvg(r))), below: poR.filter(r => r.pf < ownAvg(r)).length, vsLeague: meanOf(poR.map(r => r.pf / leaguePPG[r.y])),
      champRatio: meanOf(poR.filter(r => seasonMap.get(sKey(r.y, r.o)).champ).map(r => r.pf / ownAvg(r))) };
    trends.byWeek = weekNums.map(w => { const rs = regRows.filter(r => r.wk === w); return { wk: w, n: rs.length, rel: meanOf(rs.map(r => r.pf / leaguePPG[r.y])) }; });
    trends.form = career.filter(c => c.active && c.n >= 6).map(c => { const last = c.seasons.slice(-3), prev = c.seasons.slice(0, -3);
      const recent = meanOf(last.map(s => s.apPct)), before = meanOf(prev.map(s => s.apPct)); return { o: c.o, recent, before, d: recent - before, years: last.map(s => s.y) }; })
      .sort((a, b) => b.d - a.d || a.o - b.o);
    trends.momentum = momentum;
    trends.poRate = { n: known.length, made: known.filter(s => s.madePO).length };
    return { owners, games, rows, seasons, years, lastYear, doneYears, liveYear, leaguePPG, champs, finals, career, h2h, records, ROUND, seasonMap,
      scheduleSwap, weeklyRanks, winByScore, volatility, closeGames, winsRace, seedOutcomes, moves, gameLog,
      awards, weekNums, byWeekNum, halves, weekGrid, startAfter, rankings, elo, beatShare, ELO: { K: ELO_K, KEEP: ELO_KEEP }, odds, timeMachine, eraScores, allRegAvg, poStreaks, droughts, legacy, LEGACY, rivalries, RIV_W, ffpi, superlatives, supStats, supByO, winLine, streaky, consistency, trends };
  }

  function d3range(a, b, step = 1) { const out = []; for (let x = a; x < b; x += step) out.push(x); return out; }
  function rec(s) { return s.W + '-' + s.L + (s.T ? '-' + s.T : ''); }
  function label(g) {
    if (g.type === 'reg') return 'Wk ' + g.wk;
    if (g.type === 'po') return ROUND[g.wk];
    return 'Consolation';
  }

  // ===== Steezepot: its own tournament, its own data =====
  function buildSteeze(raw) {
    const teams = Object.keys(raw.teams);
    const games = raw.games.map(g => ({ ...g, margin: Math.abs(g.as - g.bs), total: g.as + g.bs, w: g.as > g.bs ? g.a : g.b, l: g.as > g.bs ? g.b : g.a, ws: Math.max(g.as, g.bs), ls: Math.min(g.as, g.bs) }));
    const years = [...new Set(games.map(g => g.y))].sort((a, b) => a - b);
    const kpTracked = y => games.some(g => g.y === y && (g.akp || g.bkp));
    // team-perspective rows
    const rows = [];
    games.forEach(g => {
      rows.push({ g, y: g.y, wk: g.wk, t: g.a, opp: g.b, pf: g.as, pa: g.bs, kp: g.akp, res: g.as > g.bs ? 'W' : g.as < g.bs ? 'L' : 'T' });
      rows.push({ g, y: g.y, wk: g.wk, t: g.b, opp: g.a, pf: g.bs, pa: g.as, kp: g.bkp, res: g.bs > g.as ? 'W' : g.bs < g.as ? 'L' : 'T' });
    });
    const medals = raw.medals;
    // pool standings with the league's tiebreakers: wins, then head-to-head within the tied group, then points for, then kicker points
    const standings = years.map(y => {
      const ts = [...new Set(rows.filter(r => r.y === y).map(r => r.t))];
      const line = ts.map(t => { const rs = rows.filter(r => r.y === y && r.t === t);
        return { t, W: rs.filter(r => r.res === 'W').length, L: rs.filter(r => r.res === 'L').length, T: rs.filter(r => r.res === 'T').length,
          PF: rs.reduce((a, r) => a + r.pf, 0), PA: rs.reduce((a, r) => a + r.pa, 0), KP: rs.reduce((a, r) => a + r.kp, 0), G: rs.length, rows: rs }; });
      line.forEach(l => {
        const tied = line.filter(x => x.W === l.W).map(x => x.t);
        const h = l.rows.filter(r => tied.includes(r.opp));
        l.tiedWith = tied.length - 1;
        l.h2h = h.length ? (h.filter(r => r.res === 'W').length + h.filter(r => r.res === 'T').length / 2) / h.length : null;
        l.h2hRec = h.filter(r => r.res === 'W').length + '-' + h.filter(r => r.res === 'L').length;
      });
      line.sort((a, b) => b.W - a.W || (b.h2h || 0) - (a.h2h || 0) || b.PF - a.PF || b.KP - a.KP);
      const m = medals.find(x => x.y === y);
      const goldTeams = m.gold.map(x => x.t);
      line.forEach((l, i) => { l.seed = i + 1; l.gold = goldTeams.includes(l.t); });
      // how the cut line was decided
      let note = '';
      const cut = line[1], next = line[2];
      if (next && cut.W === next.W) {
        const grp = line.filter(l => l.W === cut.W);
        const h = grp.map(l => l.h2h);
        const dn = t => raw.teams[t].display;
        if (new Set(h).size === 1) note = `${grp.map(l => dn(l.t)).join(', ')} all went ${cut.W}-${cut.L}${cut.T ? '-' + cut.T : ''} and split their games with each other, so points for decided it: ${dn(cut.t)} moved on with ${Math.round(cut.PF)}.`;
        else note = `${grp.map(l => dn(l.t)).join(', ')} all went ${cut.W}-${cut.L}${cut.T ? '-' + cut.T : ''}. ${dn(cut.t)} won the head-to-head tiebreaker (${cut.h2hRec} against the others) and moved on.`;
      }
      return { y, line, note, medal: m, kp: kpTracked(y) };
    });
    // finishing place each year: 1 gold winner, 2 gold loser, then bronze by score
    const place = {};
    medals.forEach(m => { place[m.y] = {}; m.gold.forEach((x, i) => { place[m.y][x.t] = i + 1; }); m.bronze.forEach((x, i) => { place[m.y][x.t] = 3 + i; }); });
    const sg = raw.steezegiving;
    const sgYears = [...new Set(sg.map(x => x.y))].sort((a, b) => a - b);
    const sgWinners = sgYears.map(y => { const xs = sg.filter(x => x.y === y && x.pts != null); const m = Math.max(...xs.map(x => x.pts)); return { y, winners: xs.filter(x => x.pts === m), all: xs }; });
    const table = teams.map(t => {
      const rs = rows.filter(r => r.t === t);
      const yrs = years.filter(y => rs.some(r => r.y === y));
      const W = rs.filter(r => r.res === 'W').length, L = rs.filter(r => r.res === 'L').length, T = rs.filter(r => r.res === 'T').length;
      const gold = medals.filter(m => m.gold[0].t === t).map(m => m.y);
      const silver = medals.filter(m => m.gold[1] && m.gold[1].t === t).map(m => m.y);
      const bronze = medals.filter(m => m.bronze[0] && m.bronze[0].t === t).map(m => m.y);
      const goldGames = medals.filter(m => m.gold.some(x => x.t === t));
      const medalScores = medals.flatMap(m => m.gold.concat(m.bronze).filter(x => x.t === t).map(x => x.s));
      return { t, display: raw.teams[t].display, years: yrs, n: yrs.length, W, L, T, G: W + L + T, pct: (W + T / 2) / (W + L + T),
        PF: rs.reduce((a, r) => a + r.pf, 0), PA: rs.reduce((a, r) => a + r.pa, 0), gold, silver, bronze, goldApps: goldGames.length,
        bestPlace: Math.min(...yrs.map(y => place[y][t])), avgPlace: yrs.reduce((a, y) => a + place[y][t], 0) / yrs.length,
        medalAvg: medalScores.length ? medalScores.reduce((a, b) => a + b, 0) / medalScores.length : null,
        sgWins: sgWinners.filter(w => w.winners.some(x => x.t === t)).map(w => w.y), rows: rs };
    }).map(x => ({ ...x, ppg: x.PF / x.G, papg: x.PA / x.G }));
    // head to head: pool games plus gold-medal games (the bronze round is a three-way points race, not head to head)
    const h2h = {};
    teams.forEach(a => { h2h[a] = {}; teams.forEach(b => { h2h[a][b] = { W: 0, L: 0, T: 0, list: [] }; }); });
    rows.forEach(r => { const c = h2h[r.t][r.opp]; c[r.res]++; c.list.push({ y: r.y, wk: r.wk, pf: r.pf, pa: r.pa, res: r.res, kind: 'Pool' }); });
    medals.forEach(m => { if (m.gold.length === 2) { const [x, z] = m.gold; const res = x.s > z.s ? ['W', 'L'] : x.s < z.s ? ['L', 'W'] : ['T', 'T'];
      h2h[x.t][z.t][res[0]]++; h2h[x.t][z.t].list.push({ y: m.y, wk: m.wk, pf: x.s, pa: z.s, res: res[0], kind: 'Gold' });
      h2h[z.t][x.t][res[1]]++; h2h[z.t][x.t].list.push({ y: m.y, wk: m.wk, pf: z.s, pa: x.s, res: res[1], kind: 'Gold' }); } });
    teams.forEach(a => teams.forEach(b => { const c = h2h[a][b]; c.G = c.W + c.L + c.T; c.pct = c.G ? (c.W + c.T / 2) / c.G : null; }));
    // every score posted in Steeze, pool and medal round
    const allScores = rows.map(r => ({ t: r.t, y: r.y, wk: r.wk, s: r.pf, kind: 'Pool', opp: r.opp, res: r.res, kp: r.kp }))
      .concat(medals.flatMap(m => m.gold.map((x, i) => ({ t: x.t, y: m.y, wk: m.wk, s: x.s, kind: 'Gold', res: i === 0 ? 'W' : 'L' }))
        .concat(m.bronze.map((x, i) => ({ t: x.t, y: m.y, wk: m.wk, s: x.s, kind: 'Bronze', res: i === 0 ? 'W' : 'L' })))));
    return { teams, games, rows, years, medals, standings, place, table, h2h, allScores, sg, sgYears, sgWinners, kpTracked };
  }

  const api = { build, rec, ROUND, buildSteeze };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.AFFL = api;
})(typeof window !== 'undefined' ? window : globalThis);
