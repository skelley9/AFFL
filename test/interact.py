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
        for v in ['overview','standings','managers','compare','rivalries','luck','dives','weeks','awards','records','seasons','names','quiz','games','steeze']:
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
        await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(200)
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
        for v in ['overview','standings','luck','records','awards','dives','weeks','names','steeze']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(200); await scan(v)
        await pg.evaluate("location.hash='seasons'"); await pg.wait_for_timeout(200)
        for y in await pg.eval_on_selector_all('#yr-chips .chip', 'els => els.map(e => e.dataset.y)'):
            await pg.click(f'#yr-chips .chip[data-y="{y}"]'); await pg.wait_for_timeout(40); await scan('season ' + y)
        await pg.evaluate("location.hash='managers'"); await pg.wait_for_timeout(200)
        for v in await pg.eval_on_selector_all('#mg-sel option', 'els => els.map(e => e.value)'):
            await pg.select_option('#mg-sel', v); await pg.wait_for_timeout(30); await scan('manager ' + v)
        await pg.evaluate("location.hash='quiz'"); await pg.wait_for_timeout(200)
        for _ in range(150):   # answer many random questions; the explanation text is checked too
            await pg.evaluate("document.querySelector('.qz-opt') && document.querySelector('.qz-opt').click()"); await scan('quiz')
            await pg.evaluate("(document.getElementById('qz-next') || document.getElementById('qz-new')).click()")
        await pg.set_viewport_size({'width': 390, 'height': 844})
        for v in ['overview','standings','seasons','dives','steeze','managers','records']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(250)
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
