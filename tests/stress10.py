import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1')}catch(e){}")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{m1:{id:'m1',local:true,name:'Mia',house:'couple',air:['UA','DL'],hot:['IHG'],cards:[{id:'csp'},{id:'ua'},{id:'boa'}],bal:[{p:'UR',amt:80000},{p:'UA',amt:30000}],certs:[{n:'IHG free night',v:150,exp:'2027-03-01'}],trips:[{dest:'Maui',start:'2027-03-10',end:'2027-03-17',plan:'Day 1: arrive <b>OGG</b>'}],spend:{dining:400,other:800},credit:{payFull:'yes'},created:1}}}))""")
        await pg.reload(); await pg.click('[data-t=wallet]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view')
        print('glance:', 'Everything in one place' in t, '| tiles:', await pg.locator('.tile').count())
        print('advisor transfer timing:', 'Good timing if you have a booking ready' in t)
        print('upgrade tips:', 'United:' in t and 'Delta:' in t, '| freebies:', 'Free first checked bag' in t and 'Museums on Us' in t)
        await pg.screenshot(path='/home/claude/tests/100_wallet_glance.png',full_page=True)
        await pg.locator('.tile[data-go=trips]').first.click(); await pg.wait_for_timeout(150); print('tile nav -> trips:', await pg.get_attribute('[data-t=trips]','aria-current')=='page')
        await pg.click('[data-viewplan="0"]'); t=await pg.inner_text('#sheetIn'); print('plan view escaped:', 'Day 1: arrive <b>OGG</b>' in t); await pg.click('#sheet [data-close]')
        await pg.click('#view [data-act=trip]'); await pg.fill('#tr-d','Kyoto'); await pg.fill('#tr-n','Flight UA837 conf ABC123'); await pg.click('#tripForm button[type=submit]'); await pg.wait_for_timeout(150)
        print('notes saved:', 'ABC123' in await pg.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('fph.v2')).people.m1.trips)"))
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:', ow)
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
