// AFFL Arcade: puzzle generators. Pure functions of the built league data (AFFL.build) and a seeded RNG,
// so the browser and the audit produce the same puzzles. Works in the browser and in node.
(function (root) {
  'use strict';

  // ---------- seeded randomness
  function hashStr(str) { let h = 2166136261 >>> 0; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }
  function rng(seed) { let a = (typeof seed === 'string' ? hashStr(seed) : seed) >>> 0; return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
  const pickR = (r, a) => a[Math.floor(r() * a.length)];
  const shuffleR = (r, a) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };

  // ---------- calendar: NFL Week 1 Sunday is the Sunday after Labor Day (first Monday of September)
  const DAY = 86400000;
  function week1Sunday(y) { const d = new Date(Date.UTC(y, 8, 1)); const dow = d.getUTCDay(); const firstMon = 1 + ((8 - dow) % 7); return Date.UTC(y, 8, firstMon + 6); }
  const iso = t => new Date(t).toISOString().slice(0, 10);
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const fmtDate = (s, monthOnly) => { const [y, m, d] = s.split('-').map(Number); return monthOnly ? `${MON[m - 1]} ${y}` : `${MON[m - 1]} ${d}, ${y}`; };

  // ---------- real football moments, each checked by hand. date = the day it happened (month-only ones show just the month)
  const NFL = [
    ['2010-11-15', 'Michael Vick accounts for six touchdowns as the Eagles hang 59 on Washington on Monday Night Football'],
    ['2010-12-13', "Brett Favre's streak of 297 straight regular-season starts ends"],
    ['2010-12-19', 'DeSean Jackson returns a punt for a walk-off touchdown: the Miracle at the New Meadowlands'],
    ['2011-01-08', "Marshawn Lynch's Beast Quake run knocks the defending champion Saints out of the playoffs"],
    ['2011-02-06', 'The Packers beat the Steelers in Super Bowl XLV'],
    ['2011-07-25', 'The NFL lockout ends', true],
    ['2011-09-11', 'Cam Newton throws for 422 yards in his NFL debut'],
    ['2011-12-26', "Drew Brees breaks Dan Marino's single-season passing yards record"],
    ['2012-01-08', 'Tim Tebow hits Demaryius Thomas for an 80-yard touchdown on the first play of overtime to beat the Steelers'],
    ['2012-02-05', 'The Giants beat the Patriots in Super Bowl XLVI'],
    ['2012-03-20', 'Peyton Manning signs with the Broncos'],
    ['2012-04-26', 'The Colts draft Andrew Luck first overall'],
    ['2012-09-24', 'The Fail Mary: replacement refs hand the Seahawks a win over the Packers'],
    ['2012-11-22', 'The Butt Fumble, Thanksgiving night'],
    ['2012-12-22', "Calvin Johnson breaks Jerry Rice's single-season receiving yards record"],
    ['2012-12-30', 'Adrian Peterson finishes with 2,097 rushing yards, 9 short of the record'],
    ['2013-02-03', 'The Ravens beat the 49ers in Super Bowl XLVII, the blackout game'],
    ['2013-09-05', 'Peyton Manning throws seven touchdowns against the Ravens on opening night'],
    ['2013-11-03', 'Nick Foles throws seven touchdowns against the Raiders'],
    ['2013-12-15', 'Jamaal Charles scores five touchdowns, four of them receiving, against the Raiders'],
    ['2013-12-29', 'Peyton Manning finishes with a record 55 touchdown passes'],
    ['2014-02-02', 'The Seahawks crush the Broncos 43-8 in Super Bowl XLVIII'],
    ['2014-05-08', 'Johnny Manziel goes 22nd overall in the draft'],
    ['2014-11-23', "Odell Beckham Jr.'s one-handed catch against the Cowboys"],
    ['2015-01-18', 'The AFC Championship Game that starts Deflategate'],
    ['2015-02-01', "Malcolm Butler's goal-line interception wins Super Bowl XLIX for the Patriots"],
    ['2015-04-30', 'The Buccaneers draft Jameis Winston first overall'],
    ['2016-02-07', 'The Broncos beat the Panthers in Super Bowl 50'],
    ['2016-03-07', 'Peyton Manning retires'],
    ['2016-04-28', 'The Rams draft Jared Goff first overall'],
    ['2017-02-05', 'The Patriots erase a 28-3 deficit to win Super Bowl LI'],
    ['2017-04-27', 'The Bears trade up for Mitchell Trubisky at No. 2, ahead of Patrick Mahomes and Deshaun Watson'],
    ['2018-01-14', 'The Minneapolis Miracle: Stefon Diggs walks off the Saints'],
    ['2018-02-04', 'The Philly Special: the Eagles beat the Patriots in Super Bowl LII'],
    ['2018-04-26', 'The Browns draft Baker Mayfield first overall'],
    ['2018-11-13', "Le'Veon Bell lets the deadline pass and sits out the whole season", true],
    ['2018-11-19', 'Rams 54, Chiefs 51 on Monday Night Football'],
    ['2019-02-03', 'The Patriots beat the Rams 13-3 in Super Bowl LIII'],
    ['2019-03-24', 'Rob Gronkowski retires (the first time)'],
    ['2019-04-25', 'The Cardinals draft Kyler Murray first overall'],
    ['2019-08-24', 'Andrew Luck retires at 29, two weeks before the season'],
    ['2020-02-02', 'The Chiefs beat the 49ers in Super Bowl LIV'],
    ['2020-03-20', 'Tom Brady signs with the Buccaneers'],
    ['2020-04-23', 'The Bengals draft Joe Burrow first overall'],
    ['2021-01-03', 'Derrick Henry finishes the season with 2,027 rushing yards'],
    ['2021-02-07', 'The Buccaneers beat the Chiefs in Super Bowl LV'],
    ['2021-04-29', 'The Jaguars draft Trevor Lawrence first overall'],
    ['2022-01-02', 'Antonio Brown takes off his jersey and walks off the field mid-game'],
    ['2022-01-23', '13 seconds: the Chiefs force overtime and beat the Bills'],
    ['2022-02-13', 'The Rams beat the Bengals in Super Bowl LVI'],
    ['2022-03-23', 'The Chiefs trade Tyreek Hill to the Dolphins'],
    ['2022-10-20', 'The Panthers trade Christian McCaffrey to the 49ers'],
    ['2023-02-12', 'The Chiefs beat the Eagles in Super Bowl LVII'],
    ['2023-04-24', 'The Packers trade Aaron Rodgers to the Jets'],
    ['2023-04-27', 'The Panthers draft Bryce Young first overall'],
    ['2023-09-11', 'Aaron Rodgers tears his Achilles four snaps into his Jets debut'],
    ['2023-09-24', 'Taylor Swift shows up at Arrowhead to watch Travis Kelce'],
    ['2024-02-11', 'The Chiefs beat the 49ers in overtime in Super Bowl LVIII'],
    ['2024-03-11', 'Saquon Barkley agrees to join the Eagles', true],
    ['2024-04-25', 'The Bears draft Caleb Williams first overall'],
    ['2024-12-29', 'Saquon Barkley passes 2,000 rushing yards'],
    ['2025-02-09', 'The Eagles beat the Chiefs 40-22 in Super Bowl LIX'],
    ['2025-04-24', 'The Titans draft Cam Ward first overall'],
    ['2025-04-26', 'Shedeur Sanders finally gets picked, in the fifth round'],
  ].map(([d, text, monthOnly], i) => ({ id: 'nfl' + i, src: 'nfl', date: d, t: Date.parse(d + 'T12:00:00Z'), text, when: fmtDate(d, monthOnly), y: +d.slice(0, 4) }));

  function make(D) {
    const nick = o => D.owners[o].nick;
    const reg = D.rows.filter(r => r.type === 'reg');
    const regWeeks = {}; reg.forEach(r => { regWeeks[r.y] = Math.max(regWeeks[r.y] || 0, r.wk); });
    // league Week N lines up with NFL Week N; playoff round R is the week after the regular season plus R - 1
    const nflWeek = (y, type, wk) => type === 'reg' ? wk : regWeeks[y] + wk;
    const leagueDate = (y, type, wk) => week1Sunday(y) + (nflWeek(y, type, wk) - 1) * 7 * DAY;
    const ROUND = D.ROUND || { 1: 'Wild Card', 2: 'Quarterfinal', 3: 'Semifinal', 4: 'Championship' };
    const whenL = (y, type, wk) => type === 'reg' ? `${y} season, Week ${wk}` : `${y} ${ROUND[wk].toLowerCase()} round (NFL Week ${nflWeek(y, type, wk)})`;
    const recS = s => s.W + '-' + s.L + (s.T ? '-' + s.T : '');

    // ================= TIMELINE =================
    const ev = [];
    const L = (kind, y, type, wk, text, fact) => { const t = leagueDate(y, type, wk); ev.push({ id: `${kind}-${y}-${type}-${wk}-${ev.length}`, src: 'affl', kind, y, type, wk, date: iso(t), t: t + 12 * 3600000, text, when: whenL(y, type, wk), fact }); };
    D.years.forEach(y => {
      const ss = D.seasons.filter(s => s.y === y), done = ss.every(s => s.done), last = regWeeks[y];
      if (done) {
        const ch = ss.find(s => s.champ), f = D.games.find(g => g.y === y && g.type === 'po' && g.wk === 4);
        L('title', y, 'po', 4, `${nick(ch.o)} wins the AFFL title as "${ch.team}", beating ${nick(f.w === ch.o ? f.l : f.w)} ${f.ws}-${f.ls}`, { o: ch.o, ws: f.ws, ls: f.ls });
        const lst = ss.find(s => s.last); L('last', y, 'reg', last, `${nick(lst.o)} finishes dead last at ${recS(lst)}`, { o: lst.o });
      }
      const top = ss.find(s => s.seed === 1); L('seed1', y, 'reg', last, `${nick(top.o)} locks up the #1 seed at ${recS(top)}`, { o: top.o });
      const yr = reg.filter(r => r.y === y), hi = yr.reduce((a, r) => r.pf > a.pf ? r : a), lo = yr.reduce((a, r) => r.pf < a.pf ? r : a);
      if (yr.filter(r => r.pf === hi.pf).length === 1) L('high', y, 'reg', hi.wk, `${nick(hi.o)} drops ${hi.pf} on ${nick(hi.opp)}, the highest regular-season score that year`, { o: hi.o, pf: hi.pf });
      if (yr.filter(r => r.pf === lo.pf).length === 1) L('low', y, 'reg', lo.wk, `${nick(lo.o)} puts up ${lo.pf} against ${nick(lo.opp)}, the lowest regular-season score that year`, { o: lo.o, pf: lo.pf });
      const blow = D.games.filter(g => g.y === y && g.type === 'reg').reduce((a, g) => g.margin > a.margin ? g : a);
      if (D.games.filter(g => g.y === y && g.type === 'reg' && g.margin === blow.margin).length === 1) L('blowout', y, 'reg', blow.wk, `${nick(blow.w)} beats ${nick(blow.l)} by ${blow.margin}, the biggest regular-season blowout that year`, { w: blow.w, margin: blow.margin });
      if (y > D.years[0]) ss.forEach(s => { if (!D.seasons.some(x => x.o === s.o && x.y < y)) L('debut', y, 'reg', 1, `${nick(s.o)} plays a first-ever AFFL game`, { o: s.o }); });
      ss.forEach(s => { const r1 = reg.find(r => r.y === y && r.o === s.o && r.wk === 1); if (r1 && r1.team && !/(19|20)\d\d/.test(r1.team)) L('name', y, 'reg', 1, `${nick(s.o)} takes the field as "${r1.team}"`, { o: s.o, team: r1.team }); });
    });
    D.games.filter(g => g.tie && g.type === 'reg').forEach(g => L('tie', g.y, 'reg', g.wk, `${nick(g.w)} and ${nick(g.l)} tie ${g.ws}-${g.ls}`, { a: g.w, b: g.l, s: g.ws }));
    // every time the all-time single-game scoring record fell (consolation excluded)
    let best = -1;
    D.games.filter(g => g.type !== 'cons').slice().sort((a, b) => leagueDate(a.y, a.type, a.wk) - leagueDate(b.y, b.type, b.wk) || b.ws - a.ws).forEach(g => {
      if (g.ws > best) { if (best >= 0) L('record', g.y, g.type, g.wk, `${nick(g.w)} scores ${g.ws}, a new league record for a single game`, { o: g.w, pf: g.ws, prev: best }); best = g.ws; } });
    // the #1 seed goes out in its first playoff game
    D.years.forEach(y => { const top = D.seasons.find(s => s.y === y && s.seed === 1); const pg = D.games.filter(g => g.y === y && g.type === 'po' && (g.w === top.o || g.l === top.o)).sort((a, b) => a.wk - b.wk)[0];
      if (pg && pg.l === top.o) L('upset', y, 'po', pg.wk, `The #1 seed, ${nick(top.o)}, loses its first playoff game to ${nick(pg.w)}, ${pg.ws}-${pg.ls}`, { o: top.o, w: pg.w }); });
    const ws = D.records.streaks.win[0];
    if (D.records.streaks.win[1].len < ws.len) L('streak', ws.end.y, 'reg', ws.end.wk, `${nick(ws.o)} wins a record ${ws.len}th straight regular-season game`, { o: ws.o, len: ws.len });
    const events = ev.concat(NFL).sort((a, b) => a.t - b.t || (a.id < b.id ? -1 : 1));

    const SEP = 45 * DAY;
    function timeline(seed, nPlace = 8) {
      const r = rng('timeline|' + seed), chosen = [];
      const caps = { nfl: 3, name: 1, title: 2, last: 1, seed1: 1, debut: 1, high: 1, low: 1, blowout: 1, tie: 1, streak: 1, record: 1, upset: 1 };
      const used = {}, okSep = e => chosen.every(c => Math.abs(c.t - e.t) >= SEP);
      const cat = e => e.src === 'nfl' ? 'nfl' : e.kind;
      // at least 2 real-world moments, at least 4 league ones
      const pools = shuffleR(r, events);
      for (const e of pools) { if (chosen.length >= nPlace + 1) break; const k = cat(e); if ((used[k] || 0) >= caps[k] || !okSep(e)) continue;
        const nflN = chosen.filter(c => c.src === 'nfl').length, affN = chosen.length - nflN, left = nPlace + 1 - chosen.length;
        if (e.src === 'affl' && nflN < 2 && left <= 2 - nflN) continue;
        if (e.src === 'nfl' && affN < 4 && left <= 4 - affN) continue;
        chosen.push(e); used[k] = (used[k] || 0) + 1; }
      return { seed, cards: chosen };   // cards[0] is the anchor already on the line
    }

    // ================= DEEP DIVE (rare answers dive deeper) =================
    const career = D.career, cById = new Map(career.map(c => [c.o, c]));
    const allRows = D.rows.filter(r => r.type !== 'cons');
    const countBy = (list, key) => { const m = new Map(); list.forEach(x => { const k = key(x); m.set(k, (m.get(k) || 0) + 1); }); return m; };
    const TPL = [];
    const T = (id, q, type, build, params = [null]) => params.forEach(p => TPL.push({ id, p, q: typeof q === 'function' ? q(p) : q, type, build: () => build(p) }));
    T('title', 'Name a manager who has won an AFFL title', 'mgr', () => new Map(career.filter(c => c.titles.length).map(c => [c.o, c.titles.length])));
    T('last', 'Name a manager who has finished in last place', 'mgr', () => new Map(career.filter(c => c.lasts.length).map(c => [c.o, c.lasts.length])));
    T('final', 'Name a manager who has played in a title game', 'mgr', () => new Map(career.filter(c => c.finals).map(c => [c.o, c.finals])));
    T('seed1', 'Name a manager who has been the #1 seed', 'mgr', () => new Map(career.filter(c => c.topSeeds.length).map(c => [c.o, c.topSeeds.length])));
    T('pfc', 'Name a manager who has led the league in points for a season', 'mgr', () => new Map(career.filter(c => c.pfCrowns.length).map(c => [c.o, c.pfCrowns.length])));
    T('hi', p => `Name a manager who has scored ${p}+ in a regular-season game`, 'mgr', p => countBy(reg.filter(r => r.pf >= p), r => r.o), [150, 160]);
    T('lo', p => `Name a manager who has scored under ${p} in a regular-season game`, 'mgr', p => countBy(reg.filter(r => r.pf < p), r => r.o), [45]);
    T('hiloss', p => `Name a manager who has LOST a game while scoring ${p}+`, 'mgr', p => countBy(allRows.filter(r => r.res === 'L' && r.pf >= p), r => r.o), [125]);
    T('lowin', p => `Name a manager who has WON a game while scoring under ${p}`, 'mgr', p => countBy(allRows.filter(r => r.res === 'W' && r.pf < p), r => r.o), [65]);
    T('tie', 'Name a manager who has played in a regular-season tie', 'mgr', () => new Map(career.filter(c => c.T).map(c => [c.o, c.T])));
    T('tenw', 'Name a manager who has won 10+ regular-season games in a season', 'mgr', () => countBy(D.seasons.filter(s => s.W >= 10), s => s.o));
    T('played', p => `Name a manager who played in the ${p} season`, 'mgr', p => new Map(D.seasons.filter(s => s.y === p).map(s => [s.o, cById.get(s.o).n])), [2010, 2013, 2016, 2019, 2022, 2025]);
    T('madepo', p => `Name a manager who made the playoffs in ${p}`, 'mgr', p => new Map(D.seasons.filter(s => s.y === p && s.madePO).map(s => [s.o, cById.get(s.o).poApps])), [2012, 2015, 2018, 2021, 2024]);
    const poBeat = o => countBy(allRows.filter(r => r.type === 'po' && r.res === 'W' && r.opp === o), r => r.o);
    career.filter(c => poBeat(c.o).size >= 4).forEach(c => T('beatpo', `Name a manager who has beaten ${nick(c.o)} in a playoff game`, 'mgr', () => poBeat(c.o), [c.o]));
    // year answers
    T('yseed1champ', 'Name a season the #1 seed won the title', 'year', () => new Map(D.seasons.filter(s => s.champ && s.seed === 1).map(s => [s.y, 1])));
    T('ylowchamp', 'Name a season the champion was seeded 5th or lower', 'year', () => new Map(D.seasons.filter(s => s.champ && s.seed >= 5).map(s => [s.y, 1])));
    career.filter(c => c.n >= 8).forEach(c => T('ytop3', `Name a season ${nick(c.o)} finished in the top 3`, 'year', () => new Map(c.seasons.filter(s => s.done && s.fin <= 3).map(s => [s.y, 4 - s.fin])), [c.o]));
    career.filter(c => c.n >= 8).forEach(c => T('ymiss', `Name a season ${nick(c.o)} missed the playoffs`, 'year', () => new Map(c.seasons.filter(s => !s.madePO && (s.done || s.clinch === 'out')).map(s => [s.y, 1])), [c.o]));
    // rank answers from most common to rarest; rarer correct answers are worth more depth
    function depthsOf(ans) {
      const list = [...ans].map(([k, c]) => ({ k, c })).sort((a, b) => b.c - a.c || (a.k > b.k ? 1 : -1)), n = list.length;
      list.forEach(x => { const above = list.filter(y => y.c > x.c).length, same = list.filter(y => y.c === x.c).length; const p = above + (same - 1) / 2; x.depth = n === 1 ? 1000 : Math.round(300 + 700 * p / (n - 1)); });
      return list;
    }
    const usable = TPL.map(t => ({ ...t, ans: t.build() })).filter(t => t.ans.size >= 3 && (t.type !== 'mgr' || t.ans.size <= career.length - 3));
    function deepDive(seed, n = 7) {
      const r = rng('deep|' + seed), out = [], ids = new Set();
      for (const t of shuffleR(r, usable)) { if (out.length >= n) break; if (ids.has(t.id)) continue; ids.add(t.id); out.push({ id: t.id, p: t.p, q: t.q, type: t.type, answers: depthsOf(t.ans) }); }
      return out;
    }

    // ================= SEASON FINGERPRINT =================
    function fingerprint(r) {
      const s = pickR(r, D.seasons), rs = reg.filter(x => x.y === s.y && x.o === s.o).sort((a, b) => a.wk - b.wk);
      const others = shuffleR(r, D.seasons.filter(x => x.y === s.y && x.o !== s.o)).slice(0, 3).map(x => x.o);
      const W = rs.filter(x => x.res === 'W').length, Lr = rs.filter(x => x.res === 'L').length, Tt = rs.filter(x => x.res === 'T').length;
      return { y: s.y, o: s.o, team: s.team, scores: rs.map(x => ({ wk: x.wk, pf: x.pf, res: x.res, avg: x.wkAvg })), W, L: Lr, T: Tt, avg: rs.reduce((a, x) => a + x.pf, 0) / rs.length,
        opts: shuffleR(r, [s.o, ...others]), s };
    }

    // ================= TIME MACHINE (a random stretch of weeks) =================
    const weekList = [...new Set(reg.map(r => r.y * 100 + r.wk))].sort((a, b) => a - b);
    const WM = { avg: 'highest scoring average', pct: 'best win%', wins: 'most wins (a tie counts as half)', luck: 'most wins above all-play expectation' };
    function windowQ(r) {
      for (let tries = 0; tries < 200; tries++) {
        const len = 26 + Math.floor(r() * 90), i0 = Math.floor(r() * (weekList.length - len)), a = weekList[i0], b = weekList[i0 + len - 1];
        const rs = reg.filter(x => { const k = x.y * 100 + x.wk; return k >= a && k <= b; });
        const by = new Map(); rs.forEach(x => { if (!by.has(x.o)) by.set(x.o, []); by.get(x.o).push(x); });
        const stat = [...by].map(([o, xs]) => { const W = xs.filter(x => x.res === 'W').length, Lr = xs.filter(x => x.res === 'L').length, Tt = xs.filter(x => x.res === 'T').length;
          const ap = xs.reduce((m, x) => m + (x.apw + x.apt / 2) / (x.apw + x.apl + x.apt), 0);
          return { o, G: xs.length, W, L: Lr, T: Tt, pct: (W + Tt / 2) / xs.length, avg: xs.reduce((m, x) => m + x.pf, 0) / xs.length, wins: W + Tt / 2, luck: W + Tt / 2 - ap }; }).filter(x => x.G >= 20);
        if (stat.length < 4) continue;
        const k = pickR(r, Object.keys(WM)), sorted = stat.slice().sort((x, y) => y[k] - x[k]);
        if (sorted[0][k] - sorted[1][k] < (k === 'avg' ? 0.5 : k === 'pct' ? 0.02 : 0.5)) continue;   // a clear winner only
        const opts = shuffleR(r, [sorted[0].o, ...shuffleR(r, sorted.slice(1)).slice(0, 3).map(x => x.o)]);
        return { from: { y: Math.floor(a / 100), wk: a % 100 }, to: { y: Math.floor(b / 100), wk: b % 100 }, k, label: WM[k], answer: sorted[0].o, table: sorted, opts };
      }
      return null;
    }

    // ================= HIGHER OR LOWER =================
    const HL = [
      { k: 'PF', t: s => `${nick(s.o)}'s ${s.y} regular-season points`, v: s => s.PF, f: v => Number.isInteger(v) ? String(v) : v.toFixed(1) },
      { k: 'W', t: s => `${nick(s.o)}'s ${s.y} regular-season wins`, v: s => s.W, f: v => String(v) },
      { k: 'ap', t: s => `${nick(s.o)}'s ${s.y} all-play win%`, v: s => Math.round(s.apPct * 1000) / 1000, f: v => v.toFixed(3).replace(/^0/, '') },
      { k: 'hi', t: s => `${nick(s.o)}'s best single score in ${s.y}`, v: s => Math.max(...reg.filter(r => r.y === s.y && r.o === s.o).map(r => r.pf)), f: v => Number.isInteger(v) ? String(v) : v.toFixed(1) },
    ];
    function hlPair(r, prev) {
      for (let i = 0; i < 100; i++) {
        const st = prev ? prev.st : pickR(r, HL), a = prev ? prev.b : pickR(r, D.seasons), b = pickR(r, D.seasons);
        if (a === b || st.v(a) === st.v(b)) continue;
        return { st: st, k: st.k, a, b, va: st.v(a), vb: st.v(b), ta: st.t(a), tb: st.t(b) };
      }
    }

    // ================= WHO AM I =================
    function whoAmI(r) {
      const c = pickR(r, career.filter(x => x.n >= 3)), ss = c.seasons, hi = reg.filter(x => x.o === c.o).reduce((a, x) => x.pf > a.pf ? x : a);
      const nm = pickR(r, ss), best = ss.filter(s => s.done).reduce((a, s) => s.fin < a.fin ? s : a, { fin: 99 });
      const clues = [
        `Played ${c.n} seasons${c.first === c.last ? '' : ` between ${c.first} and ${c.last}`}, with ${c.poApps} playoff trips.`,
        `Career regular-season record: ${c.W}-${c.L}${c.T ? '-' + c.T : ''}.`,
        c.titles.length ? `${c.titles.length} title${c.titles.length > 1 ? 's' : ''}, ${c.lasts.length} last-place finish${c.lasts.length === 1 ? '' : 'es'}.` : `No titles. Best finish: ${best.fin}${['th', 'st', 'nd', 'rd'][best.fin] || 'th'}.`,
        `Career-high score: ${hi.pf}, in ${hi.y} Week ${hi.wk}.`,
        `In ${nm.y} the team was called "${nm.team}".`,
      ];
      return { o: c.o, clues, nameYear: nm.y };
    }

    // ================= LEAGUE GRID =================
    const lastYear = D.lastYear, firstYear = D.years[0];
    const hasG = (o, f) => allRows.some(r => r.o === o && f(r));
    const CRIT = [
      { k: 'title', t: 'Won a title', f: c => c.titles.length > 0 },
      { k: 'notitle', t: 'Never won a title', f: c => c.titles.length === 0 },
      { k: 'last', t: 'Finished last', f: c => c.lasts.length > 0 },
      { k: 'og', t: `Played in ${firstYear}`, f: c => c.first === firstYear },
      { k: 'active', t: `Plays in ${lastYear}`, f: c => c.last === lastYear },
      { k: 'ten', t: '10+ seasons', f: c => c.n >= 10 },
      { k: 'h160', t: 'Scored 160+ in a game', f: c => hasG(c.o, r => r.pf >= 160) },
      { k: 'final', t: 'Played in a title game', f: c => c.finals > 0 },
      { k: 'seed1', t: 'Was a #1 seed', f: c => c.topSeeds.length > 0 },
      { k: 'pfc', t: 'Led the league in points', f: c => c.pfCrowns.length > 0 },
      { k: 'win', t: 'Winning career record', f: c => c.W > c.L },
      { k: 'tenw', t: 'Had a 10-win season', f: c => c.seasons.some(s => s.W >= 10) },
      { k: 'tie', t: 'Has a regular-season tie', f: c => c.T > 0 },
      { k: 'u50', t: 'Scored under 50 in a game', f: c => hasG(c.o, r => r.pf < 50) },
    ];
    const critSet = Object.fromEntries(CRIT.map(x => [x.k, new Set(career.filter(x.f).map(c => c.o))]));
    function matchable(cells) {   // every cell gets a different manager?
      const match = new Map();
      const tryCell = (i, seen) => { for (const o of cells[i]) { if (seen.has(o)) continue; seen.add(o); if (!match.has(o) || tryCell(match.get(o), seen)) { match.set(o, i); return true; } } return false; };
      return cells.every((c, i) => tryCell(i, new Set()));
    }
    function grid(seed) {
      const r = rng('grid|' + seed);
      for (let t = 0; t < 2000; t++) {
        const ks = shuffleR(r, CRIT.map(x => x.k)).slice(0, 6), rowsK = ks.slice(0, 3), colsK = ks.slice(3);
        const cells = []; rowsK.forEach(a => colsK.forEach(b => cells.push(career.filter(c => critSet[a].has(c.o) && critSet[b].has(c.o)).map(c => c.o))));
        if (cells.some(c => c.length === 0) || cells.every(c => c.length > 6)) continue;
        if (!matchable(cells)) continue;
        return { rows: rowsK.map(k => CRIT.find(x => x.k === k)), cols: colsK.map(k => CRIT.find(x => x.k === k)), cells };
      }
      return null;
    }

    return { rng, hashStr, shuffleR, pickR, events, NFL, timeline, deepDive, usable, depthsOf, fingerprint, windowQ, WM, hlPair, HL, whoAmI, grid, CRIT, critSet, leagueDate, nflWeek, iso, fmtDate, week1Sunday, SEP };
  }

  const api = { make, rng, hashStr, week1Sunday, NFL };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.AFFLGames = api;
})(typeof window !== 'undefined' ? window : globalThis);
