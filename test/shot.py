import asyncio, sys
from playwright.async_api import async_playwright
import os; SITE=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs'); D3=os.environ.get('D3_PATH', '/opt/npm-tools/node_modules/d3/dist/d3.min.js')  # local copy of d3 v7 so tests run offline
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(**({'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}), args=['--no-sandbox'])
        errs=[]
        for name,w,h,dark in [('desk',1200,900,False),('mob',390,844,True)]:
            ctx = await b.new_context(viewport={'width':w,'height':h}, color_scheme='dark' if dark else 'light', device_scale_factor=1)
            pg = await ctx.new_page()
            pg.on('console', lambda m: errs.append(m.text) if m.type=='error' else None)
            pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
            async def handle(route):
                u=route.request.url
                if 'd3.min.js' in u: await route.fulfill(path=D3, content_type='application/javascript')
                elif 'fonts.g' in u: await route.fulfill(body='', content_type='text/css')
                elif u.startswith('http://site/'):
                    f=u[len('http://site/'):].split('#')[0] or 'index.html'
                    await route.fulfill(path=f'{SITE}/{f}')
                else: await route.abort()
            await pg.route('**/*', handle)
            views = ['top','compare','weeks','awards','names','quiz','quiz/timeline','quiz/deep','quiz/grid','comps','steeze','overview','managers','rivalries','allplay','luck','trends','dives','records','seasons','games','standings'] if name=='desk' else ['top','trends','steeze','compare','quiz','quiz/timeline','quiz/grid','comps','awards']
            for v in views:
                await pg.goto(f'http://site/index.html#{v}')
                await pg.wait_for_timeout(500)
                await pg.screenshot(path=os.path.join(os.path.dirname(os.path.abspath(__file__)), f'{name}-{v.replace("/", "-")}.png'), full_page=True)
            await ctx.close()
        print('ERRORS', errs)
        await b.close()
asyncio.run(main())
