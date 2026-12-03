async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json, base64
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
AND='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1'
async def setup(pg,name,house,mode,air,hot,cards,spend,payfull='yes',opened='0',fee='400',work='none'):
    (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None)
    await pg.click('.opt[data-o=quick][data-v="0"]'); await pg.fill('#i-name',name); await pg.click(f'.opt[data-v={house}]'); await pg.click('#stepForm button[type=submit]'); await pg.click('#stepForm button[type=submit]')
    await pg.click(f'.opt[data-o=mode][data-v={mode}]'); await pg.click('#stepForm button[type=submit]')
    await pg.fill('#i-home','AUS'); await pg.click(f'.opt[data-o="work.freq"][data-v={work}]'); await pg.click('#stepForm button[type=submit]')
    for a in air: await pg.click(f'.opt[data-o=air][data-v={a}]')
    for h in hot: await pg.click(f'.opt[data-o=hot][data-v={h}]')
    await pg.click('#stepForm button[type=submit]'); await pg.click('#stepForm button[type=submit]')
    for c in cards: await pg.click(f'.opt[data-o=cards][data-v={c}]')
    await pg.click('#stepForm button[type=submit]')
    for k,v in spend.items(): await pg.fill(f'#s-{k}',str(v))
    await pg.click('#stepForm button[type=submit]')
    await pg.click(f'.opt[data-o="credit.payFull"][data-v={payfull}]'); await pg.click(f'.opt[data-o="credit.opened24"][data-v="{opened}"]'); await pg.click(f'.opt[data-o=feeOK][data-v="{fee}"]')
    await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(200)
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        A=await ((await _ctx(await b.new_context(viewport={'width':412,'height':900},user_agent=AND,device_scale_factor=2),TOUR))).new_page()
        I=await ((await _ctx(await b.new_context(viewport={'width':390,'height':844},user_agent=IOS,device_scale_factor=2),TOUR))).new_page()
        for pg,t in((A,'A'),(I,'I')):
            pg.on('pageerror',lambda e,t=t:errs.append(t+' PAGEERR '+str(e)))
            pg.on('console',lambda m,t=t:errs.append(t+' CONSOLE '+m.text) if m.type=='error' else None)
        await A.goto(URL); await A.wait_for_timeout(400)
        await A.screenshot(path='/home/claude/tests/20_welcome_android.png')
        # Phone A: Miguel, Android, holds CSP + Amex Gold, United, Hyatt
        await setup(A,'Miguel','couple','coach',['UA'],['HY'],['csp','amxg'],{'dining':800,'grocery':500,'gas':200,'travel':300,'other':1000},work='often')
        await A.click('#sheet [data-act=bal]'); await A.select_option('#nb-p','UA'); await A.fill('#nb-a','42000'); await A.click('#balForm button[type=submit]')
        await A.click('[data-t=trips]'); await A.click('#view [data-act=bal]'); await A.select_option('#nb-p','UR'); await A.fill('#nb-a','90000'); await A.click('#balForm button[type=submit]')
        await A.click('[data-t=trips]'); await A.click('#view [data-act=trip]'); await A.fill('#tr-d','Maui'); await A.fill('#tr-s','2027-03-10'); await A.fill('#tr-e','2027-03-17'); await A.fill('#tr-w','Shelly'); await A.click('#tripForm button[type=submit]')
        await A.click('[data-t=today]'); await A.click('#view [data-share]')
        link=await A.input_value('#shareTxt'); await A.click('#sheet [data-close]')
        payload=json.loads(base64.urlsafe_b64decode(link.split('#join=')[1]+'==').decode())
        print('Share payload keys:',sorted(payload.keys()))
        print('Credit/spend leaked:', any(k in payload for k in ['credit','spend','log','fb','stats','feeOK','age']))
        # reminders sheet on Android
        await A.click('#view [data-act=remind]'); await A.wait_for_timeout(200)
        await A.screenshot(path='/home/claude/tests/21_reminders_android.png',full_page=True)
        g=await A.locator('#sheet a[href^="https://calendar.google.com"]').count(); print('google cal links:',g)
        ics=await A.get_attribute('#sheet a[download]','href'); print('ics ok:', 'BEGIN%3AVCALENDAR' in ics and 'RRULE' in ics.replace('%3A',':'))
        await A.click('#sheet [data-close]')
        # Phone B: Rosa (retired, iPhone) wants a Chase card -> Miguel referral
        await I.goto(URL); await I.wait_for_timeout(300)
        await setup(I,'Rosa','retired','auto',['UA'],['HH'],['cdc'],{'dining':500,'grocery':700,'gas':200,'travel':200,'other':800},fee='100')
        await I.click('#sheet [data-act=bal]'); await I.select_option('#nb-p','UA'); await I.fill('#nb-a','18000'); await I.click('#balForm button[type=submit]')
        # import Miguel's card
        await I.goto(link); await I.wait_for_timeout(400)
        print('import msg:', (await I.inner_text('#sheetIn'))[:60].replace('\n',' '))
        await I.click('#sheet [data-close]'); await I.click('[data-sel=fam]'); await I.click('[data-t=today]'); await I.wait_for_timeout(200)
        t=await I.inner_text('#view')
        print('pool UA shown:', 'United MileagePlus: Rosa + Miguel' in t or 'United MileagePlus: Miguel + Rosa' in t)
        print('referral match shown:', 'Family referral boost' in t)
        print('trip calendar shows Maui:', 'Maui' in t)
        await I.screenshot(path='/home/claude/tests/22_family_hub_ios.png',full_page=True)
        # open shared card view
        await I.click('#view [data-sel]:not([data-share])>>nth=1') if False else None
        mig=await I.evaluate("Object.values(JSON.parse(localStorage.getItem('fph.v2')).people).find(p=>p.shared).id")
        await I.click(f'.chip[data-sel="{mig}"]'); await I.wait_for_timeout(200)
        await I.screenshot(path='/home/claude/tests/23_shared_card.png',full_page=True)
        t=await I.inner_text('#view'); print('credit visible on shared view:', 'Pay in full' in t)
        # re-import same link on A (self)
        await A.goto(link); await A.wait_for_timeout(300); print('self import msg:', (await A.inner_text('#sheetIn'))[:30].replace('\n',' ')); await A.click('#sheet [data-close]')
        # bad link
        await I.goto(URL+'#join=garbage%%%'); await I.wait_for_timeout(300); print('bad link handled:', "didn't work" in await I.inner_text('#sheetIn')); await I.click('#sheet [data-close]')
        # malicious payload
        evil=base64.urlsafe_b64encode(json.dumps({'v':1,'id':'evil1234','name':'<img src=x onerror=alert(1)>','cards':['csp','<script>'],'bal':[['UA',1e12,'x']],'trips':[['<b>x</b>','2027-01-01','','']],'air':['UA','<x>']}).encode()).decode().rstrip('=')
        await I.goto(URL+'#join='+evil); await I.wait_for_timeout(300); await I.click('#sheet [data-close]')
        await I.click('[data-sel=fam]'); print('XSS img count:', await I.evaluate("document.querySelectorAll('img[src=x]').length"))
        # AI sheet (no Claude)
        await I.click('[data-sel=fam]'); await I.click('#fab'); await I.wait_for_timeout(200)
        await I.screenshot(path='/home/claude/tests/24_ai_ios.png')
        aitxt=await I.input_value('#aiTxt'); print('AI prompt has credit:', 'paysInFull' in aitxt)
        await I.click('#sheet [data-close]')
        # Wallet referral boosts on Rosa
        ro=await I.evaluate("Object.values(JSON.parse(localStorage.getItem('fph.v2')).people).find(p=>!p.shared).id")
        await I.click(f'.chip[data-sel="{ro}"]'); await I.click('[data-t=today]'); (await I.click('#view [data-level=full]') if await I.locator('#view [data-level=full]').count() else None); await I.click('[data-t=wallet]'); await I.wait_for_timeout(200)
        t=await I.inner_text('#view'); print('wallet referral text:', [l for l in t.split('\n') if 'referral link' in l][:1])
        await I.screenshot(path='/home/claude/tests/25_wallet_ref.png',full_page=True)
        await I.click('[data-t=health]'); await I.screenshot(path='/home/claude/tests/26_health_privacy.png',full_page=True)
        # settings share toggles
        await I.click('#btnSettings'); await I.click('.opt[data-o=share][data-v=bal]'); await I.click('#sheet [data-close]')
        sh=await I.evaluate(f"JSON.parse(localStorage.getItem('fph.v2')).people['{ro}'].share"); print('share prefs after toggle:',sh)
        ow=await I.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:',ow)
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
