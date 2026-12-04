import asyncio
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        p0=await b.new_page(viewport={'width':600,'height':200}); await p0.set_content('<div style="font:40px Arial;padding:30px">Ultimate Rewards<br>45,250 points</div>'); await p0.screenshot(path='/tmp/shot.png'); await p0.close()
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        pg=await ctx.new_page(); msgs=[]
        pg.on('console',lambda m:msgs.append(m.type+': '+m.text)); pg.on('pageerror',lambda e:msgs.append('PAGEERR '+str(e)))
        await pg.goto('http://localhost:8766/index.html')
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{ocr1:{id:'ocr1',local:true,name:'O',cards:[{id:'csp'}],bal:[],created:1}}}))"""); await pg.reload(); await pg.wait_for_timeout(300)
        await pg.click('[data-t=trips]'); await pg.click('#view [data-act=easyimport]'); await pg.wait_for_timeout(200)
        await pg.set_input_files('#smart-f','/tmp/shot.png')
        for i in range(60):
            await pg.wait_for_timeout(1000); t=await pg.inner_text('#sheetIn')
            if '45' in t and 'Reading' not in t: break
        print('OCR result:', [l for l in t.split('\n') if '45' in l or 'found' in l.lower()][:4])
        print('CSP/other msgs:', [m for m in msgs if 'Content Security' in m or 'error' in m.lower()][:8])
        await b.close()
asyncio.run(main())
