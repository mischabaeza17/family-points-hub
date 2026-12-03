async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json, time
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=(await _ctx(await b.new_context(viewport={'width':360,'height':740},device_scale_factor=2),TOUR))
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        # skip-through intake with unicode long name
        (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None); await pg.fill('#i-name','José-María Ñúñez de la Peña Grande'); await pg.click('#stepForm button[type=submit]')
        for _ in range(8):
            if not await pg.locator('#stepForm').count(): break
            if await pg.locator('[data-step=skip]').count(): await pg.click('[data-step=skip]')
            else: await pg.click('#stepForm button[type=submit]')
            await pg.wait_for_timeout(60)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        t=await pg.inner_text('#view'); print('skip-through ok:', 'Import your points' in t)
        await pg.screenshot(path='/home/claude/tests/50_new_user_360.png',full_page=True)
        # bulk: 40 people, many balances/trips/ideas
        await pg.evaluate("""()=>{const s=JSON.parse(localStorage.getItem('fph.v2'));const C=['csp','amxg','vx','cdc','csprem','hh','ua','mb','hy','wfa'],P=['UA','AA','DL','HH','MAR','HY','UR','MR','C1','TY'];
          for(let i=0;i<40;i++){const id='bulk'+i;s.people[id]={id,local:i%2==0,shared:i%2==1,name:'Person '+i,house:['retired','family','couple'][i%3],kids:{k25:i%4},pet:['none','dogL','dogS'][i%3],cards:C.slice(0,1+i%10).map(id=>({id})),bal:P.map((p,j)=>({p,amt:1000*(i+j),exp:j%3?'':'2027-0'+(1+j%9)+'-15'})),spend:{dining:300+i,grocery:500,gas:200,travel:100,bills:150,other:800},credit:{payFull:'yes',opened24:i%6},trips:[{dest:'Trip '+i,start:'2027-0'+(1+i%9)+'-10',end:'2027-0'+(1+i%9)+'-14'}],ideas:[{dest:['Maui','Kyoto','Lisbon','Orlando'][i%4],why:'x'}],game:{on:i%2==0,xp:i*37,badges:[]},created:i}};localStorage.setItem('fph.v2',JSON.stringify(s))}""")
        await pg.reload(); await pg.wait_for_timeout(300)
        times={}
        for sel in ['fam','bulk0','bulk1']:
            await pg.evaluate(f"document.querySelector('.chip[data-sel=\"{sel}\"]').click()")
            for tab in ['today','wallet','trips','learn','health']:
                t0=time.time(); await pg.click(f'[data-t={tab}]'); await pg.wait_for_timeout(10); times[f'{sel}/{tab}']=round((time.time()-t0)*1000)
        print('slowest render ms:', max(times.values()), max(times,key=times.get))
        # rapid double-click on Done
        await pg.evaluate("document.querySelector('.chip[data-sel=\"bulk0\"]').click()"); await pg.click('[data-t=today]')
        btn=pg.locator('.focus [data-fb=done]'); await btn.dblclick()
        await pg.wait_for_timeout(200); print('after dblclick recs still render:', await pg.locator('.rec').count()>0)
        # family view with 40
        await pg.evaluate("document.querySelector('.chip[data-sel=\"fam\"]').click()"); await pg.click('[data-t=today]')
        t=await pg.inner_text('#view'); print('leaderboard:', 'Family leaderboard' in t, '| ideas interested tag:', 'interested' in t)
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow 360px:', ow)
        # dark + large text
        await pg.evaluate("document.documentElement.dataset.theme='dark'"); await pg.evaluate("document.querySelector('.chip[data-sel=\"bulk0\"]').click()")
        await pg.evaluate("(()=>{const s=JSON.parse(localStorage.getItem('fph.v2'));s.people.bulk0.large=true;localStorage.setItem('fph.v2',JSON.stringify(s))})()"); await pg.reload(); await pg.evaluate("document.documentElement.dataset.theme='dark'"); await pg.evaluate("document.querySelector('.chip[data-sel=\"bulk0\"]').click()")
        await pg.wait_for_timeout(200); await pg.screenshot(path='/home/claude/tests/51_dark_large.png')
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow large text:', ow)
        size=await pg.evaluate("localStorage.getItem('fph.v2').length"); print('storage KB:', round(size/1024))
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
