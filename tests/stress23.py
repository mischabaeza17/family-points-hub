"""Backup must not include sk, pk, or shareKey — these are signing material
and the backup file may be emailed or saved to cloud."""
import asyncio, json
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'

async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844})
        await ctx.add_init_script("try{localStorage.setItem('fph.tour','1')}catch(e){}")
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(300)
        # Seed a person with sk/pk/shareKey populated to prove the strip works
        await pg.evaluate("""() => localStorage.setItem('fph.v2', JSON.stringify({schema:3,people:{
          m1:{id:'m1',local:true,name:'Miguel',cards:[{id:'csp'}],bal:[{p:'UR',amt:10000}],trips:[],goals:[],
             sk:{kty:'EC',crv:'P-256',d:'SECRET_PRIV_KEY_VALUE',x:'xv',y:'yv'},
             pk:{x:'xv',y:'yv'},
             shareKey:'SECRET_SHARE_KEY',
             sig:'SECRET_SIG_VALUE',
             created:1}
        },sel:'m1'}))""")
        await pg.reload(); await pg.wait_for_timeout(500)
        # Trigger backup — intercept the clipboard write (there's no file picker in headless)
        captured = await pg.evaluate("""async () => {
          // Replace clipboard.writeText with a capture
          let got = null;
          navigator.clipboard.writeText = async (t) => { got = t; return; };
          // Disable Web Share API so we fall through to clipboard path
          navigator.canShare = () => false;
          delete navigator.share;
          await window.__fph.saveBackup?.() || (await (async()=>{
            // saveBackup isn't exposed in __fph; dispatch via the data-act handler
            const sheet = document.getElementById('sheet');
            // Simulate the saveBackup call via the function reference on window if exposed, else via app action
            document.dispatchEvent(new CustomEvent('noop'));
          })());
          // Instead invoke the action handler via click
          return got;
        }""")
        # If saveBackup wasn't callable from __fph, invoke it via the Settings sheet
        if not captured:
            await pg.evaluate("navigator.canShare = () => false; delete navigator.share;")
            await pg.evaluate("window.__cap=null; const o=navigator.clipboard.writeText.bind(navigator.clipboard); navigator.clipboard.writeText=async t=>{window.__cap=t;}")
            # Trigger the backup action via Settings → Save backup
            await pg.click('#btnSettings'); await pg.wait_for_timeout(200)
            await pg.click('#sheet button[data-act=backup]')
            await pg.wait_for_timeout(400)
            captured = await pg.evaluate("window.__cap")
        assert captured, 'saveBackup produced no clipboard text'
        # Assert no secret value appears
        for bad in ['SECRET_PRIV_KEY_VALUE','SECRET_SHARE_KEY','SECRET_SIG_VALUE']:
            assert bad not in captured, f'backup leaked {bad}: {captured[:300]}'
        # And make sure the harmless content is still there
        assert 'Miguel' in captured, 'backup should still include the name'
        assert '10000' in captured, 'backup should still include balances'
        print('OK: backup contains name+balances but no sk/shareKey/sig')
        if errs: print('ERRORS:',errs); raise SystemExit(1)
        print('\\nstress23 (backup strip sk) PASSED')
        await b.close()

asyncio.run(main())
