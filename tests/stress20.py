import asyncio, json, datetime, re
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(async()=>{with(window.__fph){return ('+expr+')}})()')
def plus(d): return (datetime.date.today()+datetime.timedelta(days=d)).isoformat()
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',level:'full',cards:[{id:'csp'},{id:'pvisa'}],bal:[],credit:{payFull:'yes',opened24:2},spend:{dining:600,grocery:500,gas:200,other:800},created:1700000000000},shel1:{id:'shel1',shared:true,name:'Shelly',cards:[{id:'csp'},{id:'hy'},{id:'hh'}],bal:[],created:2}}}))"""); await pg.reload(); await pg.wait_for_timeout(400)
        await E(pg,"(S.sel='own1',S.tab='wallet',render())")
        await pg.click('[data-act=bonusadd]'); await pg.select_option('#bf-c','csp'); await pg.fill('#bf-s','5000'); await pg.fill('#bf-d',plus(20)); await pg.fill('#bf-p','75000'); await pg.fill('#bf-x','1200'); await pg.click('#bonusForm button[type=submit]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view')
        check('bonus tracked with progress and monthly pace', 'Welcome bonus tracker' in t and '$1,200 of $5,000' in t and '/month' in t)
        await E(pg,"(S.tab='today',render())"); t=await pg.inner_text('#view')
        check('bonus deadline on Coming up timeline', 'Spend $3,800 more on Chase Sapphire Preferred' in t)
        check('bonus becomes a top suggestion', '$3,800 to go for your Chase Sapphire Preferred bonus' in t)
        await E(pg,"(S.tab='wallet',render())"); await pg.fill('#bs-0','5000'); await pg.click('[data-bonusupd="0"]'); await pg.wait_for_timeout(150)
        check('bonus completes', '✓ spend done' in await pg.inner_text('#view'))
        # other programs
        await pg.click('[data-act=otheradd]'); await pg.click('[data-oq="0"]'); await pg.fill('#of-e',plus(30)); await pg.fill('#of-u','javascript:alert(1)'); await pg.click('#otherForm button[type=submit]'); await pg.wait_for_timeout(150)
        h=await pg.inner_html('#sec-other')
        check('car rental club added from quick chip', 'National Emerald Club' in h and 'Car rental' in h and 'javascript:' not in h)
        # apply timing + referral wording
        await E(pg,"(S.people.own1.bonus=[{card:'csp',spend:5000,by:'"+plus(20)+"',spent:100}],saveLocal(),render())"); t=await pg.inner_text('#view')
        check('next-card suggestions say when to apply', 'When:' in t)
        check('apply timing waits for current bonus', 'Finish your Chase Sapphire Preferred bonus first' in t or 'No new card needed' in t)
        check('rental tip for Sapphire holders', await E(pg,"tipsFor(norm(S.people.own1)).some(x=>/Renting a car/.test(x))"))
        # bookmarks
        await pg.click('#btnSettings') if await pg.locator('#btnSettings').count() else None
        await pg.wait_for_timeout(150)
        if await pg.locator('[data-act=copyscreen]').count():
            await pg.click('[data-act=copyscreen]'); await pg.wait_for_timeout(100)
            check('copy link to this screen', (await pg.evaluate('navigator.clipboard.readText()')).endswith('#wallet'))
        else: check('copy link to this screen (settings button)', False)
        await pg.keyboard.press('Escape')
        await pg.click('.tile[data-to=freebies]'); await pg.wait_for_timeout(200)
        check('tile jump updates address for bookmarks', (await pg.evaluate('location.hash'))=='#wallet')
        # update bar
        await ctx.route('**/index.html',lambda r: r.fulfill(status=200,content_type='text/html',body='<script src="app.js?v=2099.01.01-99"></script>') if r.request.resource_type=='fetch' else r.continue_())
        await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); await pg.wait_for_timeout(600)
        check('update-ready bar appears for a newer version', await pg.locator('#updBar').count()==1)
        await pg.set_viewport_size({'width':360,'height':740}); await E(pg,"(S.tab='wallet',render())")
        check('no overflow 360', not await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"))
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
