import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1'
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},user_agent=IOS,device_scale_factor=2)
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='http://localhost:8765')
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(700)
        print('tour shown:', 'free trips hiding' in await pg.inner_text('#sheetIn'))
        await pg.screenshot(path='/home/claude/tests/80_tour.png')
        await pg.click('[data-act=tourdone]'); await pg.wait_for_timeout(200); print('iOS tour -> install-first card:', 'Step 1 on iPhone' in await pg.inner_text('#view'))
        await pg.click('[data-act=installed]'); await pg.click('#view [data-act=intake]'); await pg.wait_for_timeout(150)
        await pg.fill('#i-name','Gina')
        while await pg.locator('#stepForm').count(): await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(60)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        print('install banner (iOS, not installed):', 'Add to Home Screen' in await pg.inner_text('#view'))
        await pg.click('[data-t=trips]'); await pg.click('#view [data-act=bal]'); await pg.select_option('#nb-p','UA'); await pg.fill('#nb-a','42000'); await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(150)
        # typo: 42000 -> 420000
        await pg.click('#view [data-act=bal]'); await pg.fill('[data-bi="0"]','420000'); await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(150)
        w=await pg.locator('#balWarn').count(); print('typo guard on 10x change:', w==1)
        await pg.fill('[data-bi="0"]','43000'); await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(150)
        print('normal save after fix:', await pg.locator('#sheet.on').count()==0)
        # undo
        await pg.click('#view [data-delbal="0"]'); await pg.wait_for_timeout(150)
        print('undo toast:', await pg.locator('.toast .undo').count()==1)
        await pg.click('.toast .undo'); await pg.wait_for_timeout(150)
        bal=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('fph.v2')).people)[0].bal"); print('restored:', bal)
        # backup (no share API in headless -> clipboard)
        await pg.click('#btnSettings'); await pg.click('#sheet [data-act=backup]'); await pg.wait_for_timeout(200)
        clip=await pg.evaluate('navigator.clipboard.readText()'); print('backup json ok:', '"app":"family-points-hub"' in clip)
        await pg.click('#sheet [data-close]')
        # restore from that backup into fresh storage
        await pg.evaluate("localStorage.removeItem('fph.v2')"); await pg.reload(); await pg.wait_for_timeout(300)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-act=tourdone]'); await pg.click('#sheet [data-step="-1"]')
        await pg.click('#btnSettings'); await pg.click('#sheet [data-act=import]'); await pg.fill('#imp', clip); await pg.click('[data-act=doimport]'); await pg.wait_for_timeout(200)
        print('restore worked:', 'Gina' in await pg.inner_text('#chips'))
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
