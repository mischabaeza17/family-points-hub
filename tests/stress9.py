import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def _ctx(c):
    await c.add_init_script("try{localStorage.setItem('fph.tour','1')}catch(e){}"); return c
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        pg=await (await _ctx(await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2))).new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{v1:{id:'v1',local:true,name:'Val',house:'couple',ints:['Cooking classes','Workshops & crafts'],cards:[{id:'vx'},{id:'savor'}],bal:[{p:'C1',amt:30000},{p:'UA',amt:20000}],spend:{dining:500,grocery:600,other:900},credit:{payFull:'yes'},feeOK:400,created:1}}}))""")
        await pg.reload(); await pg.wait_for_timeout(300)
        t=await pg.inner_text('#view'); print('quick add chips:', '+ Airport lounge visit' in t, '+ Cooking class' in t)
        await pg.click('[data-qgoal=lounge]'); await pg.click('[data-qgoal=cook]'); await pg.click('[data-qgoal=workshop]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view'); print('lounge via perk:', 'Included with Capital One Venture X' in t)
        rings=await pg.locator('.ring').count(); print('rings:', rings)
        print('value bar:', 'Your travel value' in t, '| perks row:', 'Perks you can use' in t)
        print('exp note:', 'conservative' in t)
        cook=await pg.evaluate("[...document.querySelectorAll('.ringc')].map(r=>r.innerText.replace(/\\n/g,' | '))"); print(cook)
        await pg.screenshot(path='/home/claude/tests/90_rings.png',full_page=True)
        await pg.click('[data-act=goal]'); opts=await pg.locator('#g-t optgroup').count(); print('goal form groups:', opts); await pg.click('#sheet [data-close]')
        await pg.evaluate("document.documentElement.dataset.theme='dark'"); await pg.screenshot(path='/home/claude/tests/91_rings_dark.png')
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:', ow)
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
