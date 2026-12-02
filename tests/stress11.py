import asyncio, json, base64, datetime
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
def plus(days): return (datetime.date.today()+datetime.timedelta(days=days)).isoformat()
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1')}catch(e){}")
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='http://localhost:8765')
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{s1:{id:'s1',local:true,name:'Sam',house:'family',kids:{k25:2},dreams:['eu'],ints:['Museums & history'],cards:[{id:'csp'}],bal:[{p:'UA',amt:50000}],spend:{dining:300},credit:{payFull:'yes'},created:1}}}))""")
        await pg.reload(); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view'); print('add-passport rec:', 'Add passport expiry dates' in t)
        await pg.click('[data-t=trips]'); await pg.click('[data-act=docs]')
        await pg.select_option('.docrow [data-dk=type]','passport'); await pg.fill('.docrow [data-dk=who]','Lily (age 4)'); await pg.fill('.docrow [data-dk=exp]',plus(150))
        await pg.click('[data-act=adddoc]'); rows=pg.locator('.docrow'); await rows.nth(1).locator('[data-dk=who]').fill('me'); await rows.nth(1).locator('[data-dk=exp]').fill(plus(900))
        await pg.select_option('.idrow [data-ik=p]','UA'); await pg.fill('.idrow [data-ik=n]','AB 123-456 <x>'); await pg.click('#docsForm button[type=submit]'); await pg.wait_for_timeout(150)
        t=await pg.inner_text('#view'); print('docs card:', 'Lily (age 4)' in t, '| expiring red:', 'expires' in t)
        await pg.click('[data-copyid="0"]'); print('copied id:', await pg.evaluate('navigator.clipboard.readText()'))
        await pg.click('[data-act=pastadd]'); await pg.fill('#pt-d','Orlando'); await pg.fill('#pt-m','2026-03'); await pg.click('#pastForm button[type=submit]')
        await pg.click('[data-act=pastadd]'); await pg.fill('#pt-d','San Diego'); await pg.fill('#pt-m','2025-03'); await pg.click('#pastForm button[type=submit]')
        await pg.click('[data-t=today]'); t=await pg.inner_text('#view'); print('passport rec top priority:', 'Passport for Lily' in t)
        await pg.click('[data-t=health]'); t=await pg.inner_text('#view'); print('learned card:', 'What the hub has learned' in t, '| month learned:', 'often travel in Mar' in t, '| party:', '2 kids' in t)
        await pg.screenshot(path='/home/claude/tests/110_learned.png',full_page=True)
        await pg.click('[data-t=today]'); await pg.click('#view [data-act=remind]'); r=await pg.inner_text('#sheetIn'); print('passport reminder:', 'Passport (Lily' in r); await pg.click('#sheet [data-close]')
        await pg.click('#view [data-share]'); link=await pg.input_value('#shareTxt'); await pg.click('#sheet [data-close]')
        pl=json.loads(base64.urlsafe_b64decode(link.split('#join=')[1]+'==').decode()); print('docs/ids leaked in card:', any(k in pl for k in ['docs','ids','past']), '| AB123 in link:', 'AB123' in json.dumps(pl))
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:', ow)
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
