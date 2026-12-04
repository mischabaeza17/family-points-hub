import asyncio, json, base64
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(async()=>{with(window.__fph){return ('+expr+')}})()')
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',level:'full',cards:[{id:'csp'}],air:['UA'],bal:[{p:'UR',amt:90000},{p:'UA',amt:20000}],goals:[{tpl:'hi',qty:1},{tpl:'dom',qty:1}],created:1700000000000},mom1:{id:'mom1',local:true,name:'Mom',level:'simple',house:'retired',game:{on:true,xp:20,badges:[]},cards:[{id:'amxg'}],bal:[{p:'MR',amt:60000}],created:1700000000001}}}))"""); await pg.reload(); await pg.wait_for_timeout(250)
        await E(pg,"(S.sel='own1',render())")
        t=await pg.inner_text('#view')
        safe=await E(pg,"Math.round(safeValue(norm(S.people.own1)))"); best=await E(pg,"Math.round(balValue(norm(S.people.own1)))")
        print('best',best,'safe',safe)
        check('safe estimate shown and lower than best case', 'Safe estimate' in t and 0<safe<best)
        check('flight count says "up to"', 'up to' in t)
        await pg.click('[data-t=trips]'); t=await pg.inner_text('#view')
        check('goal booking help present', 'Check prices & award seats' in t or 'Ready — how to book' in t)
        await pg.click('.goalhelp summary >> nth=0'); h=await pg.inner_html('.goalhelp >> nth=0')
        check('goal help links to cash price and United award search', 'google.com/travel/flights' in h and 'united.com' in h)
        # game mode removed: family view never shows quests/leaderboard/'Family fun' wrapper
        await E(pg,"(S.sel='fam',S.tab='today',render())"); t=await pg.inner_text('#view')
        check('no game extras in family view', 'Family fun' not in t and 'Family quests' not in t and 'leaderboard' not in t.lower())
        # simple: next step before update button
        await E(pg,"(S.sel='mom1',S.tab='today',render())"); hv=await pg.inner_html('#view')
        check('simple: next step comes before Update button', hv.find('Your next step') < hv.find('Update my points'))
        # one-tap paste
        link=URL+'#join='+base64.urlsafe_b64encode(json.dumps({'v':1,'id':'sis7','name':'Sis','cards':['amxg']}).encode()).decode().rstrip('=')
        await pg.evaluate("l=>navigator.clipboard.writeText(l)",link)
        await E(pg,"(S.sel='fam',S.tab='today',render())"); await pg.click('#view [data-act=pastejoin]'); await pg.click('[data-act=clippaste]'); await pg.wait_for_timeout(400)
        check('one-tap paste joins family card', await E(pg,"!!S.people.sis7"))
        await pg.click('#sheet [data-close]') if await pg.locator('#sheet.on').count() else None
        await pg.evaluate("()=>navigator.clipboard.writeText('hello')"); await pg.click('#view [data-act=pastejoin]'); await pg.click('[data-act=clippaste]'); await pg.wait_for_timeout(200)
        check('non-link clipboard gives friendly message', "doesn't look like" in await pg.inner_text('#pjMsg'))
        await pg.screenshot(path='/home/claude/tests/170_paste.png')
        await pg.set_viewport_size({'width':360,'height':740}); await pg.click('#sheet [data-close]'); await E(pg,"(S.sel='own1',S.tab='trips',render())")
        check('no overflow 360 (trips with goal help)', not await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"))
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
