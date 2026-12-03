async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=(await _ctx(await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2),TOUR))
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({people:{a1:{id:'a1',local:true,name:'Ana',cards:[{id:'csp'}],bal:[{p:'UA',amt:30000}],spend:{dining:300},credit:{payFull:'yes'},created:1}}}))""")
        await pg.reload(); await pg.wait_for_timeout(200)
        await pg.click('#btnSettings'); await pg.click('[data-act=look]')
        await pg.click('[data-look=pal][data-v=sunset]'); await pg.click('[data-look=mode][data-v=dark]'); await pg.click('[data-look=bg][data-v=dots]'); await pg.click('[data-look=text][data-v=xl]'); await pg.click('[data-look=density][data-v=compact]')
        await pg.click('[data-tabhide=learn]'); await pg.click('[data-tabmv=health][data-d="-1"]')
        await pg.screenshot(path='/home/claude/tests/70_look_sheet.png')
        await pg.click('#sheet [data-close]')
        st=await pg.evaluate("({theme:document.documentElement.dataset.theme,bg:document.documentElement.dataset.bg,xl:document.documentElement.classList.contains('xl'),sea:getComputedStyle(document.documentElement).getPropertyValue('--sea'),tabs:[...document.querySelectorAll('#tabs button:not(.hide)')].map(b=>b.dataset.t)})")
        print('look applied:', st)
        await pg.screenshot(path='/home/claude/tests/71_sunset_dark_xl.png')
        await pg.reload(); await pg.wait_for_timeout(200)
        st2=await pg.evaluate("[...document.querySelectorAll('#tabs button:not(.hide)')].map(b=>b.dataset.t)"); print('persisted tabs:', st2)
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow xl:', ow)
        # high contrast light
        await pg.click('#btnSettings'); await pg.click('[data-act=look]'); await pg.click('[data-look=pal][data-v=contrast]'); await pg.click('[data-look=mode][data-v=light]'); await pg.click('[data-act=lookreset]'); await pg.click('#sheet [data-close]')
        st3=await pg.evaluate("({theme:document.documentElement.dataset.theme||'auto',tabs:[...document.querySelectorAll('#tabs button:not(.hide)')].length})"); print('reset:', st3)
        # corrupted storage
        await pg.evaluate("localStorage.setItem('fph.v2','{\"people\":{\"x1\":{\"id\":\"x1\",\"name\":null,\"cards\":\"oops\",\"bal\":[null,{\"p\":5}],\"credit\":7,\"game\":\"x\"},\"bad id!\":{\"id\":\"bad id!\"},\"n\":null}}')")
        await pg.reload(); await pg.wait_for_timeout(200)
        for t in ['today','wallet','trips','learn','health']:
            await pg.click(f'[data-t={t}]')
        print('corrupt data survived, people:', await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('fph.v2')||'{}').people||{}).length"))
        print('backup kept:', await pg.evaluate("!!localStorage.getItem('fph.v2.bak')"))
        # unparseable JSON
        await pg.evaluate("localStorage.setItem('fph.v2','{not json')"); await pg.reload(); await pg.wait_for_timeout(200)
        print('unparseable -> recovery sheet:', "couldn't read your saved data" in (await pg.inner_text('#sheetIn')).lower(), '| corrupt copy kept:', await pg.evaluate("localStorage.getItem('fph.v2.corrupt')==='{not json'"))
        await pg.click('[data-act=recover]'); await pg.wait_for_timeout(100)
        # storage full simulation
        await pg.evaluate("(()=>{const o=Storage.prototype.setItem;Object.defineProperty(Storage.prototype,'setItem',{configurable:true,value:function(k,v){if(k==='fph.v2')throw new DOMException('full','QuotaExceededError');return o.call(this,k,v)}})})()")
        (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None); await pg.fill('#i-name','Q'); 
        for _ in range(5):
            if await pg.locator('#stepForm').count(): await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(80)
        await pg.wait_for_timeout(300); print('quota warning:', "Couldn't save" in await pg.inner_text('#sheetIn') if await pg.locator('#sheet.on').count() else 'no sheet')
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
