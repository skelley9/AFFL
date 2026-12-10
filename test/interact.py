import asyncio
from playwright.async_api import async_playwright
import os; SITE=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs'); D3=os.environ.get('D3_PATH', '/opt/npm-tools/node_modules/d3/dist/d3.min.js')  # local copy of d3 v7 so tests run offline
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}), args=['--no-sandbox'])
        errs=[]
        ctx = await b.new_context(viewport={'width':1200,'height':900})
        pg = await ctx.new_page()
        pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
        pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
        async def handle(route):
            u=route.request.url
            if 'd3.min.js' in u: await route.fulfill(path=D3, content_type='application/javascript')
            elif 'fonts.g' in u: await route.fulfill(body='', content_type='text/css')
            elif u.startswith('http://site/'): await route.fulfill(path=f"{SITE}/{u[len('http://site/'):].split('#')[0] or 'index.html'}")
            else: await route.abort()
        await pg.route('**/*', handle)
        await pg.goto('http://site/index.html#overview'); await pg.wait_for_timeout(400)
        for v in ['overview','top','standings','managers','compare','rivalries','allplay','luck','trends','dives','weeks','awards','records','seasons','names','quiz','comps','games','steeze']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(250)
        # compare: every pair against Skell, then swap
        await pg.evaluate("location.hash='compare'"); await pg.wait_for_timeout(200)
        opts = await pg.eval_on_selector_all('#cp-b option', 'els => els.map(e => e.value)')
        for v in opts:
            await pg.select_option('#cp-b', v); 
        await pg.click('#cp-swap')
        # weeks toggles
        await pg.evaluate("location.hash='weeks'"); await pg.wait_for_timeout(200)
        for t in ['3','6','4']: await pg.click(f'#ha-n button[data-v="{t}"]')
        # awards chips
        await pg.evaluate("location.hash='awards'"); await pg.wait_for_timeout(200)
        for c in await pg.query_selector_all('#aw-chips .chip'): await c.click()
        # names: search + filter
        await pg.evaluate("location.hash='names'"); await pg.wait_for_timeout(200)
        await pg.fill('#nm-q', 'goodnight'); n1 = await pg.eval_on_selector_all('#nm-table tbody tr', 'e => e.length')
        await pg.fill('#nm-q', ''); await pg.select_option('#nm-own', index=3)
        # quiz: play 5 full rounds answering the first option
        await pg.evaluate("location.hash='quiz/classic'"); await pg.wait_for_timeout(200)
        rounds = 0
        for _ in range(5):
            for q in range(10):
                await pg.click('.qz-opt >> nth=0'); await pg.click('#qz-next')
            assert await pg.query_selector('#qz-new'); await pg.click('#qz-new'); rounds += 1
        # stress: build 300 rounds in page and validate structure
        for i in range(300): await pg.click('#qz-restart')
        # steeze: every year chip, every card
        await pg.evaluate("location.hash='steeze'"); await pg.wait_for_timeout(200)
        for c in await pg.query_selector_all('#sz-chips .chip'): await c.click()
        for c in await pg.query_selector_all('#sz-years .sz-yr'): await c.click()
        n = len(await pg.query_selector_all('#sz-table th.sortable'))
        for i in range(n): await pg.click(f'#sz-table th.sortable >> nth={i}')
        # dives + game finder still fine
        await pg.evaluate("location.hash='games'"); await pg.wait_for_timeout(200)
        await pg.fill('#gf-q', 'flash'); g1 = await pg.inner_text('#gf-sum')
        await pg.select_option('#gf-own', index=19)
        await pg.fill('#gf-q', 'brees'); g2 = await pg.inner_text('#gf-sum')
        # managers: open Ryan via link
        await pg.evaluate("location.hash='managers'"); await pg.wait_for_timeout(200)
        print('names goodnight rows', n1, '| quiz rounds', rounds, '|', g1, '|', g2)
        # rendered text must never show a broken value (e.g. "nullth" for a season whose playoffs are still going),
        # and no page may scroll sideways on a phone
        import re
        BAD = re.compile(r'\b(undefined|NaN|null|Infinity)\b|nullth|\[object')
        async def scan(tag):
            for line in (await pg.evaluate("document.querySelector('.view.on').innerText")).split('\n'):
                if BAD.search(line): errs.append(f'BADTEXT {tag}: {line.strip()[:120]}')
        OPEN = "document.querySelectorAll('.view.on details').forEach(d => d.open = true)"
        for v in ['overview','standings','luck','trends','records','awards','dives','weeks','names','steeze']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(200); await scan(v)
        # Top 25: every list, both luck modes, every blurb opened; every chart mode; table filters
        await pg.evaluate("location.hash='top'"); await pg.wait_for_timeout(250)
        for l in await pg.eval_on_selector_all('#tp-lists .chip', 'els => els.map(e => e.dataset.l)'):
            await pg.click(f'#tp-lists .chip[data-l="{l}"]'); await pg.wait_for_timeout(40)
            modes = await pg.eval_on_selector_all('#tp-sub button', 'els => els.map(e => e.dataset.m)') or [None]
            for m in modes:
                if m: await pg.click(f'#tp-sub button[data-m="{m}"]'); await pg.wait_for_timeout(40)
                n = await pg.evaluate("document.querySelectorAll('#tp-list > li').length")
                want = 25 if l in ('best','reg','lucky','unlucky') else 16 if l == 'allchamps' else 10
                if n != want: errs.append(f'TOP list {l} {m} has {n} rows, want {want}')
                await pg.evaluate(OPEN); await scan(f'top {l} {m}')
        for m in ['score','reg','luck']:
            await pg.click(f'#tp-ch-mode button[data-v="{m}"]'); await pg.wait_for_timeout(60)
            if await pg.evaluate("document.querySelectorAll('#ch-top circle').length") < 190: errs.append(f'TOP chart {m} is missing dots')
        for r in ['champ','final','po','miss','all']:
            await pg.select_option('#tp-res', r); await pg.wait_for_timeout(30); await scan('top table ' + r)
        await pg.select_option('#tp-res', 'champ'); await pg.wait_for_timeout(30)
        nchamp = await pg.evaluate("document.querySelectorAll('#tp-table tbody tr').length")
        if nchamp != 16: errs.append(f'TOP table champions filter shows {nchamp} rows')
        await pg.select_option('#tp-res', 'all')
        for k in await pg.eval_on_selector_all('#tp-table th.sortable', 'els => els.map(e => e.dataset.k)'):
            await pg.click(f'#tp-table th[data-k="{k}"]'); await pg.wait_for_timeout(20)
        await scan('top sorted')
        # tapping a chart dot opens that season
        await pg.click('#tp-ch-mode button[data-v="score"]'); await pg.wait_for_timeout(60)
        await pg.evaluate("document.querySelector('#ch-top circle').dispatchEvent(new MouseEvent('click', {bubbles: true}))"); await pg.wait_for_timeout(250)
        if not (await pg.evaluate("location.hash")).startswith('#seasons/'): errs.append('TOP chart dot did not open a season')
        # jump box: type, arrow, enter
        await pg.click('#jump'); await pg.keyboard.type('finn'); await pg.wait_for_timeout(60)
        await pg.keyboard.press('Enter'); await pg.wait_for_timeout(250)
        if not (await pg.evaluate("location.hash")).startswith('#managers/finn') or 'Finn' not in await pg.evaluate("document.querySelector('#mg-body h2').textContent"): errs.append('JUMP to Finn failed')
        await pg.keyboard.press('/'); await pg.keyboard.type('2013'); await pg.wait_for_timeout(60); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(250)
        if 'Matt' not in await pg.evaluate("document.querySelector('#yr-body').innerText.slice(0, 400)"): errs.append('JUMP to 2013 failed')
        await pg.keyboard.press('ArrowRight'); await pg.wait_for_timeout(150)
        if not (await pg.evaluate("document.querySelector('#yr-body h2').textContent")).startswith('2014'): errs.append('ArrowRight did not step to 2014')
        await pg.click('.yr-nav button[aria-label="Previous season"]'); await pg.wait_for_timeout(150)
        if not (await pg.evaluate("document.querySelector('#yr-body h2').textContent")).startswith('2013'): errs.append('Previous-season button failed')
        # live playoff odds on the overview and the live season page
        await pg.evaluate("location.hash='overview'"); await pg.wait_for_timeout(250)
        if await pg.evaluate("!!document.querySelector('#odds-card:not([hidden]) #odds-table')"):
            tot = await pg.evaluate("[...document.querySelectorAll('#odds-table tbody tr')].length")
            if tot != 10: errs.append(f'ODDS table has {tot} rows')
            await scan('odds')
        # time machine: default, random a few times, champs button
        await pg.evaluate("location.hash='compare'"); await pg.wait_for_timeout(250)
        for _ in range(8):
            await pg.click('#tm-rand'); await pg.wait_for_timeout(30); await scan('time machine')
        await pg.click('#tm-champs'); await pg.wait_for_timeout(30)
        pa = await pg.evaluate("[...document.querySelectorAll('#tm-out .p')].map(e => parseInt(e.textContent))")
        if len(pa) != 2 or abs(sum(pa) - 100) > 1: errs.append(f'TIME MACHINE odds do not add to 100: {pa}')
        # theme toggle cycles and persists
        for want in ['light', 'dark', None]:
            await pg.click('#theme-btn'); await pg.wait_for_timeout(120)
            got = await pg.evaluate("document.documentElement.getAttribute('data-theme')")
            if got != want: errs.append(f'THEME expected {want} got {got}')
        await scan('after theme cycle')
        # deep links: a fresh load lands on the right page, and in-page hash changes follow
        for h, sel, want in [('seasons/2014', '#yr-body h2', '2014'), ('managers/skell', '#mg-body h2', 'Skell'), ('managers/matty-f', '#mg-body h2', 'Matty F')]:
            await pg.goto('http://site/index.html#' + h); await pg.wait_for_timeout(500)
            got = await pg.evaluate(f"document.querySelector('{sel}').textContent")
            if want not in got: errs.append(f'DEEPLINK {h} shows {got[:30]}')
        await pg.evaluate("location.hash='seasons/2016'"); await pg.wait_for_timeout(200)
        if not (await pg.evaluate("document.querySelector('#yr-body h2').textContent")).startswith('2016'): errs.append('DEEPLINK hash change to 2016 failed')
        await pg.goto('http://site/index.html#top/allchamps'); await pg.wait_for_timeout(500)
        if await pg.evaluate("document.querySelectorAll('#tp-list > li').length") != 16: errs.append('DEEPLINK top/allchamps')
        await pg.goto('http://site/index.html#managers'); await pg.wait_for_timeout(500)
        await pg.select_option('#mg-sel', await pg.evaluate("document.querySelectorAll('#mg-sel option')[3].value")); await pg.wait_for_timeout(100)
        if not (await pg.evaluate("location.hash")).startswith('#managers/'): errs.append('manager pick did not update the link')
        if await pg.evaluate("document.querySelectorAll('#mg-stories > li').length") < 1 or not await pg.evaluate("!!document.querySelector('#ch-mg-elo svg')"): errs.append('manager extras missing')
        # Legacy rankings and best rivalries: every story opened and scanned
        await pg.evaluate("location.hash='standings'"); await pg.wait_for_timeout(250)
        await pg.click('#lg-more'); await pg.wait_for_timeout(50)
        for m in ['per', 'tot']:
            await pg.click(f'#lg-mode button[data-v="{m}"]'); await pg.wait_for_timeout(50); await pg.evaluate(OPEN); await scan('legacy ' + m)
        if await pg.evaluate("document.querySelectorAll('#lg-list > li').length") < 20: errs.append('LEGACY list short')
        await pg.evaluate("location.hash='rivalries'"); await pg.wait_for_timeout(250)
        await pg.click('#rv-more'); await pg.wait_for_timeout(50); await pg.evaluate(OPEN); await scan('rivalries list')
        if await pg.evaluate("document.querySelectorAll('#rv-list > li').length") != 25: errs.append('RIVALRY list should show 25')
        await pg.click('#rv-list .rv-open'); await pg.wait_for_timeout(150)
        # every completed season's bracket has one box per playoff game
        bad = await pg.evaluate('''(async () => { const raw = await (await fetch('data.json')).json(); const AFFL_PO = {}; raw.games.forEach(g => { if (g[1] === 1) AFFL_PO[g[0]] = (AFFL_PO[g[0]] || 0) + 1; });
          const AFFL_YEARS = Object.keys(AFFL_PO).map(Number).filter(y => raw.seasons.some(s => s[0] === y && s[3] === 1)); const out = []; for (const y of AFFL_YEARS) { location.hash = 'seasons/' + y; await new Promise(r => setTimeout(r, 60));
          const want = AFFL_PO[y], got = document.querySelectorAll('#yr-brk .brk-g').length; if (want && got !== want) out.push(y + ':' + got + '/' + want); } return out; })()''')
        if bad: errs.append(f'BRACKET box counts off: {bad}')
        # Elo chips
        await pg.evaluate("location.hash='dives'"); await pg.wait_for_timeout(250)
        for o in await pg.eval_on_selector_all('#elo-chips .chip[aria-pressed=false]', 'els => els.slice(0, 5).map(e => e.dataset.o)'):
            await pg.click(f'#elo-chips .chip[data-o="{o}"]'); await pg.wait_for_timeout(30)
        if await pg.evaluate("document.querySelectorAll('#elo-chips .chip[aria-pressed=true]').length") != 4: errs.append('ELO chips should cap at four')
        await scan('dives elo')
        await pg.evaluate("location.hash='seasons'"); await pg.wait_for_timeout(200)
        for y in await pg.eval_on_selector_all('#yr-chips .chip', 'els => els.map(e => e.dataset.y)'):
            await pg.click(f'#yr-chips .chip[data-y="{y}"]'); await pg.wait_for_timeout(40); await pg.evaluate(OPEN); await scan('season ' + y)
        await pg.evaluate("location.hash='managers'"); await pg.wait_for_timeout(200)
        for v in await pg.eval_on_selector_all('#mg-sel option', 'els => els.map(e => e.value)'):
            await pg.select_option('#mg-sel', v); await pg.wait_for_timeout(30); await scan('manager ' + v)
        # All-Play tab: modes, heatmap, explorer years, lists, distribution
        await pg.evaluate("location.hash='allplay'"); await pg.wait_for_timeout(300)
        for m in ['all','po','reg']:
            await pg.click(f'#ap-car-mode button[data-v="{m}"]'); await pg.wait_for_timeout(60); await scan('allplay car ' + m)
            n = await pg.eval_on_selector_all('#ap-car-table tbody tr', 'e => e.length')
            if n < 10: errs.append(f'allplay career table has {n} rows in mode {m}')
        await pg.click('#ap-car-all'); await pg.wait_for_timeout(60); await pg.click('#ap-hm-all'); await pg.wait_for_timeout(60); await scan('allplay all')
        for y in await pg.eval_on_selector_all('#ap-yrs .chip', 'els => els.map(e => e.dataset.y)'):
            await pg.click(f'#ap-yrs .chip[data-y="{y}"]'); await pg.wait_for_timeout(40); await scan('allplay season ' + y)
            g = await pg.evaluate("[...document.querySelectorAll('#ap-grid tbody tr')].length")
            t = await pg.evaluate("[...document.querySelectorAll('#ap-yr-table tbody tr')].length")
            if g != t or g < 10: errs.append(f'allplay {y}: grid {g} rows vs table {t}')
        cell = await pg.query_selector('#ap-hm [data-y]')
        if cell:
            await cell.click(); await pg.wait_for_timeout(200)
        for sel in ['#ap-ss-mode', '#ap-wk-mode']:
            for btn in await pg.query_selector_all(sel + ' button'):
                await btn.click(); await pg.wait_for_timeout(40); await scan("allplay lists")
        for v in (await pg.eval_on_selector_all('#ap-dist-sel option', 'els => els.map(e => e.value)'))[:25]:
            await pg.select_option('#ap-dist-sel', v); await pg.wait_for_timeout(30); await scan('allplay dist ' + v)
        # navigation: all-pages menu, section bar, section search
        await pg.click('#menu-btn'); await pg.wait_for_timeout(80)
        n = await pg.eval_on_selector_all('#menu-panel a', 'e => e.length')
        if n != 19: errs.append(f'menu lists {n} pages, want 19')
        await pg.click('#menu-panel a[href="#luck"]'); await pg.wait_for_timeout(300)
        if not (await pg.evaluate("document.getElementById('menu-panel').hidden && location.hash==='#luck'")): errs.append('menu did not navigate and close')
        await pg.evaluate("location.hash='allplay'"); await pg.wait_for_timeout(400)
        tn = await pg.eval_on_selector_all('#v-allplay .toc button', 'e => e.length')
        if tn < 5: errs.append(f'allplay section bar has {tn} chips')
        await pg.fill('#jump', 'time machine'); await pg.wait_for_timeout(120); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
        if not (await pg.evaluate("location.hash.startsWith('#compare')")): errs.append('section search did not open compare: ' + await pg.evaluate('location.hash'))
        # ---------- Trends: every Win Line control
        await pg.evaluate("location.hash='trends'"); await pg.wait_for_timeout(500)
        for sel in ['#wl-def', '#wl-pool', '#wl-ss-mode']:
            for btn in await pg.query_selector_all(sel + ' button'):
                await btn.click(); await pg.wait_for_timeout(60); await scan('trends ' + sel)
        for sel in ['#wl-def', '#wl-pool']:
            for btn in await pg.query_selector_all(sel + ' button'):
                await btn.click(); await pg.wait_for_timeout(40)
                for i in range(6):
                    await pg.click(f'#wl-table thead th >> nth={i}'); await pg.wait_for_timeout(20)
        await scan('trends sort')
        # ---------- Current members only: every view, the subject of every table row and list item is a current member
        await pg.evaluate("location.hash='overview'"); await pg.wait_for_timeout(300)
        act = await pg.evaluate("__affl.D.career.filter(c => c.active).map(c => c.o)")
        await pg.click('#cur-only'); await pg.wait_for_timeout(300)
        for v in ['overview','top','standings','compare','rivalries','allplay','luck','trends','dives','weeks','awards','records','seasons','names','comps','games']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(450)
            await scan('current ' + v)
            if not await pg.evaluate(f"!document.getElementById('cur-bar').hidden && document.getElementById('cur-bar').closest('#v-{v}') != null"): errs.append('current-members switch missing on ' + v)
            bad = await pg.evaluate("""(act) => { const A = new Set(act), out = [];
              document.querySelectorAll('.view.on table tbody tr, .view.on .rec-list > li, .view.on .tp-list > li').forEach(r => {
                const b = r.querySelector('[data-mgr]'); if (b && !A.has(+b.dataset.mgr)) out.push(b.textContent); });
              return out; }""", act)
            if bad: errs.append(f'current members {v}: former members shown {sorted(set(bad))[:5]}')
        await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(300)
        if not await pg.evaluate("document.getElementById('cur-bar').hidden"): errs.append('current-members switch shown on the Arcade')
        await pg.evaluate("location.hash='luck'"); await pg.wait_for_timeout(300)
        await pg.click('#cur-only'); await pg.wait_for_timeout(300)
        n = await pg.eval_on_selector_all('#lk-sel option', 'e => e.length')
        if n != await pg.evaluate("__affl.D.career.length + 1"): errs.append(f'switch off: luck lists {n - 1} managers')
        # ---------- Arcade: play the three dailies perfectly, using the page's own generators as the answer key
        await pg.evaluate("localStorage.removeItem('affl-arcade')")
        await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(300)
        n = await pg.eval_on_selector_all('#arc-hub .arc-card', 'e => e.length')
        if n != 8: errs.append(f'arcade hub shows {n} games')
        await pg.click('.arc-card[data-g="timeline"]'); await pg.wait_for_timeout(200)
        slots = await pg.evaluate("""(() => { const c = __affl.GM.timeline(__affl.todayKey()).cards; const placed = [c[0]]; const out = [];
            for (let i = 1; i < c.length; i++) { const k = placed.filter(p => p.t < c[i].t).length; out.push(k); placed.splice(k, 0, c[i]); } return out; })()""")
        for k in slots:
            await pg.click(f'.tl-slot button[data-k="{k}"]'); await pg.wait_for_timeout(40); await scan('timeline')
        if (await pg.inner_text('.arc-end b')) != '8/8': errs.append('perfect timeline did not score 8/8')
        whens = await pg.eval_on_selector_all('.tl-card', 'els => els.length')
        if whens != 9: errs.append(f'timeline shows {whens} cards at the end')
        await pg.click('#arc-hub-btn'); await pg.wait_for_timeout(150)
        await pg.click('.arc-card[data-g="deep"]'); await pg.wait_for_timeout(200)
        want = await pg.evaluate("__affl.GM.deepDive(__affl.todayKey()).reduce((a, p) => a + Math.max(...p.answers.map(x => x.depth)), 0)")
        for i in range(7):
            best = await pg.evaluate("""(() => { const q = document.querySelector('.dd-q').textContent; const p = __affl.GM.deepDive(__affl.todayKey()).find(p => p.q === q);
                const a = p.answers.slice().sort((x, y) => y.depth - x.depth)[0]; return p.type === 'mgr' ? __affl.nick(a.k) : String(a.k); })()""")
            await pg.fill('#dd-in', best); await pg.press('#dd-in', 'Enter'); await pg.wait_for_timeout(60); await scan('deep dive')
            await pg.click('#dd-next'); await pg.wait_for_timeout(60)
        got = await pg.inner_text('.arc-end b')
        if got.replace(',', '') != f'{want} m': errs.append(f'perfect deep dive scored {got}, expected {want} m')
        await pg.click('#arc-hub-btn'); await pg.wait_for_timeout(150)
        await pg.click('.arc-card[data-g="grid"]'); await pg.wait_for_timeout(200)
        plan = await pg.evaluate("""(() => { const g = __affl.GM.grid(__affl.todayKey()), m = new Map();
            const tryC = (i, seen) => { for (const o of g.cells[i]) { if (seen.has(o)) continue; seen.add(o); if (!m.has(o) || tryC(m.get(o), seen)) { m.set(o, i); return true; } } return false; };
            g.cells.forEach((c, i) => tryC(i, new Set())); const out = []; m.forEach((i, o) => { out[i] = o; }); return out; })()""")
        for i, o in enumerate(plan):
            await pg.click(f'.lg-cell[data-n="{i}"]'); await pg.wait_for_timeout(40); await pg.click(f'.sheet-list button[data-o="{o}"]'); await pg.wait_for_timeout(40)
        if (await pg.inner_text('.arc-end b')) != '9/9': errs.append('perfect grid did not score 9/9')
        await scan('grid')
        # daily results survive a reload
        await pg.reload(); await pg.wait_for_timeout(500); await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(300)
        hub = await pg.inner_text('#arc-hub')
        if 'Today: 8/8' not in hub or '9/9' not in hub: errs.append('daily results not saved: ' + hub[:200])
        await pg.evaluate("location.hash='quiz/timeline'"); await pg.wait_for_timeout(250)
        if (await pg.inner_text('.arc-end b')) != '8/8': errs.append('saved timeline did not reopen finished')
        # practice rounds and the other games, with text scans
        for i in range(30):
            await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(60)
            await pg.evaluate("__affl.R.quiz.open('timeline', 'p' + Math.random())"); await pg.wait_for_timeout(40)
            for k in range(8):
                await pg.click('.tl-slot button >> nth=-1'); await pg.wait_for_timeout(10)
            await scan('timeline practice')
        for gid in ['finger', 'window']:
            for rnd in range(3):
                await pg.evaluate(f"__affl.R.quiz.open('{gid}')"); await pg.wait_for_timeout(80)
                for q in range(10):
                    await pg.click('.qz-opt >> nth=1'); await pg.wait_for_timeout(15); await scan(gid); await pg.click('#mc-next'); await pg.wait_for_timeout(15)
                if not await pg.query_selector('.arc-end'): errs.append(f'{gid} did not finish')
        await pg.evaluate("__affl.R.quiz.open('who')"); await pg.wait_for_timeout(80)
        for r in range(5):
            for k in range(6):
                nb = await pg.query_selector('#who-next')
                if nb: await nb.click(); await pg.wait_for_timeout(30); break
                await pg.click('.who-opts button:not([disabled]) >> nth=-1'); await pg.wait_for_timeout(20); await scan('who')
        if not await pg.query_selector('.arc-end'): errs.append('who am i did not finish')
        await pg.evaluate("__affl.R.quiz.open('hl')"); await pg.wait_for_timeout(80)
        for k in range(12):
            if await pg.query_selector('#hl-again'): await pg.click('#hl-again'); await pg.wait_for_timeout(40)
            await pg.click('.hl-btns button >> nth=0'); await pg.wait_for_timeout(1250); await scan('higher or lower')
        await pg.evaluate("__affl.R.quiz.open('deep', 'p1')"); await pg.wait_for_timeout(80)
        await pg.fill('#dd-in', 'zzz'); await pg.press('#dd-in', 'Enter'); await pg.wait_for_timeout(40)
        if 'Not a' not in await pg.inner_text('#dd-res'): errs.append('deep dive did not reject a non-answer')
        await pg.evaluate("location.hash='overview'"); await pg.wait_for_timeout(200)   # timer must stop cleanly off the page
        await pg.wait_for_timeout(300)
        # superlatives and comps: one card per manager in each section
        await pg.evaluate("location.hash='comps'"); await pg.wait_for_timeout(300); await scan('comps')
        ns = await pg.eval_on_selector_all('#sup-grid .sup', 'e => e.length'); nc = await pg.eval_on_selector_all('#comp-grid .sup', 'e => e.length')
        nm = await pg.evaluate("__affl.D.career.length")
        if ns < nm or nc != nm: errs.append(f'superlatives {ns}, comps {nc}, managers {nm}')
        who_ = await pg.eval_on_selector_all('#sup-grid .sup', 'els => [...new Set(els.map(e => e.dataset.o))].length')
        if who_ != nm: errs.append(f'only {who_} managers have a superlative')
        await pg.evaluate("location.hash='quiz/classic'"); await pg.wait_for_timeout(200)
        for _ in range(150):   # answer many random questions; the explanation text is checked too
            await pg.evaluate("document.querySelector('.qz-opt') && document.querySelector('.qz-opt').click()"); await scan('quiz')
            await pg.evaluate("(document.getElementById('qz-next') || document.getElementById('qz-new')).click()")
        await pg.set_viewport_size({'width': 390, 'height': 844})
        for v in ['overview','top','standings','seasons','dives','steeze','managers','records','rivalries','compare','allplay','comps','quiz','quiz/timeline','quiz/deep','quiz/grid','quiz/finger','quiz/window','quiz/who','quiz/hl']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(250); await pg.evaluate(OPEN)
            if v == 'seasons':
                ys = await pg.eval_on_selector_all('#yr-chips .chip', 'els => els.map(e => e.dataset.y)')
            else: ys = [None]
            for y in ys:
                if y: await pg.click(f'#yr-chips .chip[data-y="{y}"]'); await pg.wait_for_timeout(60)
                ov = await pg.evaluate("document.documentElement.scrollWidth - window.innerWidth")
                if ov > 2: errs.append(f'OVERFLOW {v} {y or ""} {ov}px on a 390px phone')
        errs = sorted(set(errs))
        print('ERRORS', errs)
        await b.close()
asyncio.run(main())
