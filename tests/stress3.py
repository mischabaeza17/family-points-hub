async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
AND='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=(await _ctx(await b.new_context(viewport={'width':412,'height':900},user_agent=AND,device_scale_factor=2),TOUR))
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='http://localhost:8765')
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({people:{h1:{id:'h1',local:true,name:'Ana',house:'family',air:['WN'],hot:['MAR'],dreams:['eu'],cards:[{id:'cfu'},{id:'amxg'}],spend:{dining:600,grocery:800,gas:300,travel:150,bills:250,other:900},credit:{payFull:'yes',opened24:2},work:{style:'remote',freq:'some'},feeOK:400,created:1}}}))""")
        await pg.reload(); await pg.wait_for_timeout(300)
        t=await pg.inner_text('#view'); print('remote bills rec:', 'phone, internet' in t.lower(), '| no-FX rec:', 'foreign transaction' in t)
        await pg.click('[data-t=trips]'); await pg.click('[data-act=easyimport]')
        await pg.click('#sheet details.card summary'); await pg.click('[data-act=copyimp]'); clip=await pg.evaluate('navigator.clipboard.readText()'); print('import prompt ok:', clip.startswith('Read the attached') and 'csp=' in clip)
        await pg.fill('#impTxt','Sure! Here you go:\nFPH1:{"bal":[["MAR",61000,"2027-02-01"],["UR",45000,""],["XX",5,""]],"cards":["mb","nope"]}')
        await pg.click('[data-act=doimp]'); prev=await pg.inner_text('#impPrev'); print('preview:', prev.replace('\n',' | ')[:160])
        await pg.click('[data-act=saveimp]'); await pg.wait_for_timeout(200)
        p=await pg.evaluate("JSON.parse(localStorage.getItem('fph.v2')).people.h1"); print('imported bal:', [(x['p'],x['amt']) for x in p['bal']], 'cards:', [c['id'] for c in p['cards']])
        await pg.click('[data-act=easyimport]'); await pg.click('#sheet details.card summary'); await pg.fill('#impTxt','garbage'); await pg.click('[data-act=doimp]'); print('bad paste msg:', 'Couldn' in await pg.inner_text('#impMsg2')); await pg.click('#sheet [data-close]')
        await pg.click('[data-act=cert]'); await pg.fill('#ce-n','Marriott free night 35k'); await pg.fill('#ce-v','250'); await pg.fill('#ce-e','2027-01-10'); await pg.click('#certForm button[type=submit]')
        t=await pg.inner_text('#view'); print('long weekends listed:', 'Presidents' in t or 'MLK' in t or 'New Year' in t, '| checklist:', 'REAL ID' in t)
        await pg.screenshot(path='/home/claude/tests/30_trips_new.png',full_page=True)
        await pg.click('[data-t=today]'); await pg.click('#view [data-act=remind]'); r=await pg.inner_text('#sheetIn')
        print('reminder kinds:', {k:(k in r) for k in ['credits','Plan ','expires in','check-in']})
        ics=await pg.get_attribute('#sheet a[download]','href'); print('6pm alarm:', '-PT6H' in ics.replace('%3A',':').replace('%2D','-'))
        await pg.click('#sheet [data-close]')
        await pg.click('[data-t=today]'); (await pg.click('#view [data-level=full]') if await pg.locator('#view [data-level=full]').count() else None); await pg.click('[data-t=wallet]'); t=await pg.inner_text('#view'); print('bills row:', 'Streaming & phone' in t)
        # holidays sanity
        h=await pg.evaluate("usHolidays(2027).map(x=>x.n+':'+x.d)") if False else None
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
