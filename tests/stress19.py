import asyncio, json, base64, datetime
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
        await pg.evaluate(f"""()=>localStorage.setItem('fph.v2',JSON.stringify({{schema:3,people:{{own1:{{id:'own1',local:true,name:'Miguel',level:'full',home:'AUS',cards:[{{id:'csp'}},{{id:'pvisa'}}],air:['WN'],bal:[{{p:'UR',amt:40000,exp:'{plus(10)}'}}],goals:[{{tpl:'hi',qty:1}}],trips:[{{dest:'Aspen',start:'{plus(40)}'}}],created:1700000000000}}}}}}))"""); await pg.reload(); await pg.wait_for_timeout(500)
        # add person -> invite by name only
        await pg.evaluate("navigator.share=undefined")
        await pg.click('.chip.add'); t=await pg.inner_text('#sheetIn')
        check('Add person offers invite / set up / paste', all(x in t for x in ['Invite them','Set it up for them','Paste their link']))
        await pg.fill('#ap-name','Shelly'); await pg.click('[data-act=apinvite]'); await pg.wait_for_timeout(200)
        check('invite with just a name copies an invite', 'Family Points Hub' in await pg.evaluate('navigator.clipboard.readText()'))
        await E(pg,"(S.sel='fam',S.tab='today',closeSheet&&0,render())") ; await pg.click('#sheet [data-close]') if await pg.locator('#sheet.on').count() else None
        await E(pg,"(S.sel='fam',S.tab='today',render())")
        check('Shelly shows as invited', 'invited' in (await pg.inner_text('#view')).lower() and await E(pg,"Object.values(S.people).some(p=>p.pending&&p.name==='Shelly')"))
        link=URL+'#join='+base64.urlsafe_b64encode(json.dumps({'v':1,'id':'shel1','name':'Shelly','cards':['csp','hy','hh']}).encode()).decode().rstrip('=')
        await pg.goto(link); await pg.wait_for_timeout(400)
        check('her real card replaces the invite', await E(pg,"!Object.values(S.people).some(p=>p.pending)&&!!S.people.shel1"))
        await pg.click('#sheet [data-close]') if await pg.locator('#sheet.on').count() else None
        # email invite builds a mailto
        await pg.click('.chip.add'); await pg.fill('#ap-name','Dad'); await pg.fill('#ap-to','not an email'); await pg.click('[data-act=apinvite]')
        check('bad contact gets friendly message', "doesn't look like" in await pg.inner_text('#apMsg'))
        await pg.click('#sheet [data-close]')
        # timeline + badge
        await E(pg,"(S.sel='own1',S.tab='today',render())"); t=await pg.inner_text('#view')
        check('Coming up timeline shows expiring points and trip', 'Coming up' in t and 'expire' in t and 'Trip: Aspen' in t)
        check('Today tab badge shows urgent count', await pg.evaluate("!!document.querySelector('nav.tabs [data-t=today] .badge')"))
        # live preview + progress toast
        await pg.click('[data-t=trips]'); await pg.click('#view [data-act=bal]'); await pg.fill('[data-bi="0"]','80000'); await pg.wait_for_timeout(100)
        check('live preview updates while typing', '+' in await pg.inner_text('#livePrev') and 'Hawaii' in await pg.inner_text('#livePrev'))
        await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(300)
        check('progress note after saving', await pg.evaluate("[...document.querySelectorAll('.toast')].some(t=>/Points now worth/.test(t.textContent))"))
        # freebies tile jumps
        await pg.click('[data-t=wallet]'); await pg.click('.tile[data-to=freebies]'); await pg.wait_for_timeout(500)
        check('Freebies tile scrolls to Freebies section', await pg.evaluate("(()=>{const e=document.getElementById('sec-freebies');if(!e)return false;const r=e.getBoundingClientRect();return r.top<window.innerHeight&&r.bottom>0&&e.classList.contains('flash')})()"))
        # news only relevant
        await pg.click('[data-t=learn]'); t=await pg.inner_text('#view')
        check('news hides programs he does not use', 'Other news' in t and 'British Airways Household' not in t.split('Other news')[0])
        check('news keeps Southwest (he flies it)', 'Southwest Companion Pass' in t.split('Other news')[0])
        check('home-airport tip in expert tips', await E(pg,"tipsFor(norm(S.people.own1)).some(x=>/San José/.test(x))"))
        check('Prime Visa card from feed', await E(pg,"!!card('pvisa')"))
        # install help (no beforeinstallprompt in test)
        await E(pg,"(S.tab='today',render())")
        await pg.evaluate("()=>{const b=document.createElement('button');b.dataset.act='installhelp';b.id='ih';document.body.appendChild(b)}"); await pg.click('#ih')
        check('install help explains Chrome steps', 'Install app' in await pg.inner_text('#sheetIn'))
        await pg.set_viewport_size({'width':360,'height':740}); await pg.click('#sheet [data-close]')
        check('no overflow 360', not await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"))
        await pg.screenshot(path='/home/claude/tests/190_today_timeline.png',full_page=False)
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
