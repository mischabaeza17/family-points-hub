"""Settings shows the app version, 'Check for update' reports a result, and
'Copy diagnostics' produces a log with NO names, cards, programs or balances."""
import asyncio
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'

async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844})
        await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.evaluate("""() => localStorage.setItem('fph.v2', JSON.stringify({schema:3,people:{
          m1:{id:'m1',local:true,name:'Zelda',level:'full',cards:[{id:'csp'}],bal:[{p:'UR',amt:98765}],trips:[],goals:[],spend:{dining:400},credit:{payFull:'yes'},created:1}
        },sel:'m1'}))""")
        await pg.reload(); await pg.wait_for_timeout(600)
        ver = await pg.evaluate("document.querySelector('script[src*=\"app.js\"]').src.split('v=')[1]")

        # Quick Add with a sentence containing a card + amount — must log counts only
        await pg.click('#view [data-act=quickadd]'); await pg.wait_for_timeout(150)
        await pg.fill('#qa-t','Signed up for Sapphire Preferred, 75k bonus after $5,000')
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(200)
        await pg.click('#sheet [data-close]'); await pg.wait_for_timeout(150)

        # Settings shows version
        await pg.click('#btnSettings'); await pg.wait_for_timeout(200)
        txt = await pg.inner_text('#sheet')
        assert ver in txt, f'version {ver} not shown in Settings'
        print('OK: Settings shows version', ver)

        # Check for update gives a definite answer
        await pg.click('#sheet [data-act=checkupd]'); await pg.wait_for_timeout(800)
        msg = await pg.inner_text('#updMsg')
        assert 'latest' in msg or 'new version' in msg, f'unexpected update message: {msg!r}'
        print('OK: Check for update ->', msg)

        # Copy diagnostics — capture clipboard
        await pg.evaluate("window.__cap=null; navigator.clipboard.writeText=async t=>{window.__cap=t}")
        await pg.click('#sheet [data-act=copydiag]'); await pg.wait_for_timeout(300)
        diag = await pg.evaluate("window.__cap")
        assert diag and 'Version '+ver in diag, 'diagnostics missing version'
        assert 'feed' in diag and 'quickadd' in diag, f'diagnostics missing events:\n{diag}'
        for bad in ['Zelda','98765','98,765','Sapphire','csp','Ultimate','5,000','75k']:
            assert bad.lower() not in diag.lower(), f'diagnostics leaked {bad!r}:\n{diag}'
        print('OK: diagnostics include version + events, and no names/cards/balances/typed text')

        if errs: print('ERRORS:',errs); raise SystemExit(1)
        print('\nstress26 (version + diagnostics) PASSED')
        await b.close()

asyncio.run(main())
