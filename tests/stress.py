async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json, sys
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def savebal(pg):
    await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(100)
    if await pg.locator('[data-act=balok]').count():
        print('typo guard triggered'); await pg.click('[data-act=balok]'); await pg.wait_for_timeout(100)
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=(await _ctx(await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2),TOUR))
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' and 'fonts' not in m.text else None)
        await pg.goto(URL); await pg.wait_for_timeout(500)
        await pg.screenshot(path='/home/claude/tests/01_welcome.png',full_page=True)
        # T1 intake, retired, XSS name
        await pg.click('text=Set up my profile')
        await pg.click('.opt[data-o=quick][data-v="0"]'); await pg.fill('#i-name','<img src=x onerror=alert(1)>Rosa')
        await pg.click('.opt[data-v=retired]'); await pg.click('#stepForm button[type=submit]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-v=auto]'); await pg.click('.opt[data-o=large][data-v="1"]'); await pg.click('#stepForm button[type=submit]')
        await pg.fill('#i-home','aus'); await pg.click('.opt[data-v=none]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o=air][data-v=WN]'); await pg.click('.opt[data-o=hot][data-v=HH]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o=dreams][data-v=hi]'); await pg.click('.opt[data-o=ints][data-v="Museums & history"]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o=cards][data-v=wn]'); await pg.click('.opt[data-o=cards][data-v=cfu]'); await pg.click('#stepForm button[type=submit]')
        for k,v in [('dining','400'),('grocery','600'),('gas','250'),('travel','200'),('other','900')]:
            await pg.fill(f'#s-{k}',v)
        await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o="credit.payFull"][data-v=yes]'); await pg.click('.opt[data-o="credit.opened24"][data-v="0"]'); await pg.click('.opt[data-o=feeOK][data-v="100"]')
        await pg.click('#stepForm button[type=submit]')
        await pg.wait_for_timeout(300)
        await pg.screenshot(path='/home/claude/tests/02_reveal.png',full_page=True)
        await pg.click('#sheet [data-act=bal]')
        await pg.select_option('#nb-p','WN'); await pg.fill('#nb-a','85,000'); await pg.fill('#nb-e','2026-12-20')
        await savebal(pg)
        # add more balance: huge number & bad input
        await pg.click('[data-t=trips]'); await pg.click('[data-act=bal]')
        await pg.select_option('#nb-p','HH'); await pg.fill('#nb-a','999999999999'); await savebal(pg)
        await pg.click('[data-act=bal]'); await pg.select_option('#nb-p','UR'); await pg.fill('#nb-a','abc-12'); await savebal(pg)
        await pg.click('[data-act=goal]'); await pg.fill('#g-q','2'); await pg.select_option('#g-t','hi'); await pg.click('#goalForm button[type=submit]')
        await pg.screenshot(path='/home/claude/tests/03_trips.png',full_page=True)
        await pg.click('[data-t=today]'); await pg.wait_for_timeout(200)
        await pg.screenshot(path='/home/claude/tests/04_today_retired.png',full_page=True)
        xss=await pg.evaluate("document.querySelectorAll('img[src=x]').length")
        print('XSS imgs injected:',xss)
        # T2 second person: young family coach, work traveler, carries balance
        (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None)
        await pg.click('.opt[data-o=quick][data-v="0"]'); await pg.fill('#i-name','Dani'); await pg.click('.opt[data-v=family]'); await pg.click('#stepForm button[type=submit]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-v=coach]'); await pg.click('#stepForm button[type=submit]')
        await pg.fill('#i-home','SAT'); await pg.click('.opt[data-o="work.freq"][data-v=often]'); await pg.click('.opt[data-o="work.personalCard"][data-v=yes]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o=air][data-v=UA]'); await pg.click('.opt[data-o=hot][data-v=HY]'); await pg.click('#stepForm button[type=submit]')
        await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o=cards][data-v=csp]'); await pg.click('.opt[data-o=cards][data-v=amxg]'); await pg.click('#stepForm button[type=submit]')
        await pg.fill('#s-dining','700'); await pg.fill('#s-gas','300'); await pg.click('#stepForm button[type=submit]')
        await pg.click('.opt[data-o="credit.payFull"][data-v=no]'); await pg.click('#stepForm button[type=submit]')
        await pg.wait_for_timeout(200); await pg.click('#sheet [data-close]')
        await pg.screenshot(path='/home/claude/tests/05_today_family_coach.png',full_page=True)
        t=await pg.inner_text('#view'); print('PAYFULL top rec present:', 'Pay balances in full' in t)
        await pg.click('[data-t=wallet]'); await pg.screenshot(path='/home/claude/tests/06_wallet.png',full_page=True)
        t=await pg.inner_text('#view'); print('Next card blocked when carrying balance:', 'Not right now' in t)
        await pg.click('[data-t=learn]'); await pg.screenshot(path='/home/claude/tests/07_news.png',full_page=True)
        await pg.click('[data-t=health]'); await pg.screenshot(path='/home/claude/tests/08_health.png',full_page=True)
        # feedback learning
        await pg.click('[data-t=today]')
        n0=await pg.locator('.rec').count()
        await pg.locator('[data-fb=no]').first.click(); n1=await pg.locator('.rec').count()
        print('recs before/after Not-for-me:',n0,n1)
        # family view
        await pg.click('[data-sel=fam]'); await pg.wait_for_timeout(200)
        await pg.screenshot(path='/home/claude/tests/09_family.png',full_page=True)
        # T3 bulk: 12 people injected, malformed data
        await pg.evaluate("""()=>{const s=JSON.parse(localStorage.getItem('fph.v2'));for(let i=0;i<12;i++){s.people['bulk'+i]={id:'bulk'+i,name:'P'+i,cards:[null,{id:'nope'},{id:'vx'}],bal:[{p:'ZZZ',amt:'x'},{p:'UA',amt:5e6}],spend:'bad',goals:[{tpl:'zzz'}],created:i}};s.people['broken']={id:'broken',cards:'x',bal:{},air:'UA'};localStorage.setItem('fph.v2',JSON.stringify(s))}""")
        await pg.reload(); await pg.wait_for_timeout(400)
        for tab in ['today','wallet','trips','learn','health']:
            await pg.click(f'[data-t={tab}]')
        await pg.click('[data-sel=broken]')
        for tab in ['today','wallet','trips','learn','health']:
            await pg.click(f'[data-t={tab}]')
        await pg.click('[data-sel=fam]'); await pg.click('[data-t=today]')
        await pg.screenshot(path='/home/claude/tests/10_bulk_family.png',full_page=True)
        # T4 coach w/o sample & plan fallback
        await pg.click('#fab'); await pg.wait_for_timeout(200); print('ai fallback:', len(await pg.input_value('#aiTxt'))>100)
        await pg.click('#sheet [data-close]')
        await pg.click('[data-sel=bulk0]'); await pg.click('[data-t=trips]'); await pg.click('[data-act=plan]'); await pg.fill('#t-d','Kyoto'); await pg.click('#planForm button[type=submit]')
        print('plan fallback:', 'Planning checklist' in await pg.inner_text('#planOut'))
        await pg.click('#sheet [data-close]')
        # T5 localStorage blocked
        ctx2=(await _ctx(await b.new_context(viewport={'width':1280,'height':900}),TOUR))
        await ctx2.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
        pg2=await ctx2.new_page(); pg2.on('pageerror',lambda e:errs.append('PAGEERR2 '+str(e)))
        await pg2.goto(URL); await pg2.wait_for_timeout(300); await pg2.screenshot(path='/home/claude/tests/11_desktop_nostorage.png')
        # overflow check
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('horizontal overflow on phone:',ow)
        # dark mode
        await pg.evaluate("document.documentElement.dataset.theme='dark'"); await pg.click('[data-t=today]'); await pg.screenshot(path='/home/claude/tests/12_dark.png')
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
