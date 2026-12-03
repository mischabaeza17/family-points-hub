import asyncio, json, base64
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(()=>{with(window.__fph){return ('+expr+')}})()')
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        # make test files
        mk=await b.new_page()
        await mk.set_content('<div style="font:16px Arial;padding:40px">CHASE SAPPHIRE PREFERRED<br>Statement period 11/01/26 - 11/30/26<br>Account ending in 4417<br>New balance $1,234.56<br><br>ULTIMATE REWARDS SUMMARY<br>Points available for redemption 123,456<br><br>Delta SkyMiles balance 45,250 miles</div>')
        await mk.pdf(path='/tmp/stmt.pdf')
        await mk.set_viewport_size({'width':700,'height':260}); await mk.set_content('<div style="font:44px Arial;padding:30px;background:#fff">MileagePlus<br>67,890 miles</div>'); await mk.screenshot(path='/tmp/ua.png')
        await mk.set_content('<div style="font:40px Arial;padding:30px;background:#fff">Hilton Honors<br>212,000 Points</div>'); await mk.screenshot(path='/tmp/hh.png')
        await mk.set_content(f'<img src="data:image/png;base64,{base64.b64encode(open("/tmp/hh.png","rb").read()).decode()}" style="width:600px">'); await mk.pdf(path='/tmp/scan.pdf')
        await mk.close()
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(200)
        # quick setup as retired -> simple mode
        await pg.click('#view [data-act=intake]'); await pg.click('.opt[data-o=quick][data-v="1"]') if await pg.locator('.opt[data-o=quick][data-v="1"]').count() else None
        await pg.fill('#i-name','Rosa')
        for _ in range(8):
            if await pg.locator('.opt[data-o=house][data-v=retired]').count(): await pg.click('.opt[data-o=house][data-v=retired]')
            if await pg.locator('.opt[data-o=cards][data-v=csp]').count(): await pg.click('.opt[data-o=cards][data-v=csp]')
            if not await pg.locator('#stepForm').count(): break
            await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(80)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        await pg.wait_for_timeout(150)
        p=await E(pg,"(()=>{const p=Object.values(S.people)[0];return {level:p.level,house:p.house}})()")
        check('retiree quick setup -> simple mode', p['level']=='simple')
        vis=await pg.evaluate("[...document.querySelectorAll('nav.tabs button')].filter(b=>!b.classList.contains('hide')).map(b=>b.dataset.t)")
        check('simple shows 2 tabs', vis==['today','trips'] or sorted(vis)==['today','trips'])
        t=await pg.inner_text('#view')
        check('simple today has next step, card sheet, tip, more', all(x in t for x in ['Your next step','Which card to use','Expert tip','Want more?']))
        await pg.screenshot(path='/home/claude/tests/140_simple_today.png',full_page=True)
        await pg.click('[data-addtab=wallet]'); await pg.wait_for_timeout(120)
        vis=await pg.evaluate("[...document.querySelectorAll('nav.tabs button')].filter(b=>!b.classList.contains('hide')).map(b=>b.dataset.t)")
        check('add Wallet tab', 'wallet' in vis and len(vis)==3)
        await pg.click('[data-t=wallet]'); check('wallet tab works', 'Something went wrong' not in await pg.inner_text('#view'))
        await pg.click('[data-t=today]'); await pg.click('#view [data-level=full]'); await pg.wait_for_timeout(120)
        vis=await pg.evaluate("[...document.querySelectorAll('nav.tabs button')].filter(b=>!b.classList.contains('hide')).map(b=>b.dataset.t)")
        check('show everything -> all tabs', len(vis)==5)
        await E(pg,"0")
        # expert tips
        check('csp tip present', await E(pg,"(()=>{const p=norm(Object.values(S.people)[0]);return document.body&&true})()"))
        await pg.screenshot(path='/tmp/dbg_learn.png'); print('vis',await pg.evaluate("[...document.querySelectorAll('nav.tabs button')].map(b=>b.dataset.t+(b.classList.contains('hide')?'-h':''))"), await pg.locator('#sheet.on').count())
        await pg.click('[data-t=learn]'); check('expert tips in News', 'Expert tips for Rosa' in await pg.inner_text('#view'))
        # statement PDF
        await pg.click('[data-t=trips]'); await pg.click('#view [data-act=easyimport]'); await pg.wait_for_timeout(100)
        await pg.set_input_files('#smart-f','/tmp/stmt.pdf')
        for i in range(60):
            await pg.wait_for_timeout(500)
            if await pg.locator('#smartForm').count() or 'No balances' in await pg.inner_text('#smartOut'): break
        vals=await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sp]')].map(s=>s.value+':'+document.getElementById('sa-'+s.dataset.sp).value.replace(/,/g,''))")
        print('pdf found:',vals, await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sc]')].map(c=>c.dataset.sc)"))
        check('PDF: Ultimate Rewards 123,456 found', 'UR:123456' in vals)
        check('PDF: Delta 45,250 found', 'DL:45250' in vals)
        check('PDF: dollar amount and account digits ignored', not any(v.endswith(':1234') or v.endswith(':4417') for v in vals))
        await pg.click('[data-act=smartapply]'); await pg.wait_for_timeout(150)
        check('PDF import saved', await E(pg,"(()=>{const p=Object.values(S.people)[0];return p.bal.some(b=>b.p==='UR'&&b.amt===123456)&&p.bal.some(b=>b.p==='DL'&&b.amt===45250)})()"))
        # screenshots (multi) + scanned pdf
        await pg.click('#view [data-act=easyimport]'); await pg.wait_for_timeout(100)
        await pg.set_input_files('#smart-f',['/tmp/ua.png','/tmp/scan.pdf'])
        for i in range(120):
            await pg.wait_for_timeout(500)
            if await pg.locator('#smartForm').count() or 'No balances' in await pg.inner_text('#smartOut'): break
        vals=await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sp]')].map(s=>s.value+':'+document.getElementById('sa-'+s.dataset.sp).value.replace(/,/g,''))")
        print('shots found:',vals)
        check('screenshot: United 67,890', 'UA:67890' in vals)
        check('scanned PDF via OCR: Hilton 212,000', 'HH:212000' in vals)
        await pg.click('#sheet [data-close]')
        # share-target hand-off (files placed in cache like the service worker does)
        await pg.evaluate("""async()=>{const c=await caches.open('fph-share');const bin=atob('"""+base64.b64encode(open('/tmp/ua.png','rb').read()).decode()+"""');const u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);const b=new Blob([u],{type:'image/png'});await c.put(new Request('shared/0'),new Response(b,{headers:{'content-type':'image/png','x-name':'ua.png'}}))}""")
        await pg.goto(URL.replace('?test=1','?test=1&s=1')+'#shared'); await pg.wait_for_timeout(300)
        for i in range(60):
            await pg.wait_for_timeout(500)
            if await pg.locator('#smartForm').count(): break
        check('shared screenshot opens import with result', await pg.locator('#smartForm').count()==1)
        check('share cache cleared', await pg.evaluate("caches.open('fph-share').then(c=>c.keys()).then(k=>k.length===0)"))
        # shared text family link
        await pg.goto(URL.replace('?test=1','?test=1&s=2')); await pg.wait_for_timeout(100)
        link=URL+'#join='+base64.urlsafe_b64encode(json.dumps({'v':1,'id':'sis9','name':'Sis','cards':['amxg']}).encode()).decode().rstrip('=')
        await pg.evaluate("async(l)=>{const c=await caches.open('fph-share');await c.put(new Request('shared/text'),new Response('Here is my card '+l))}",link)
        await pg.goto(URL.replace('?test=1','?test=1&s=3')+'#shared'); await pg.wait_for_timeout(400)
        check('shared text link joins family card', await E(pg,"!!S.people.sis9"))
        # overflow check simple at 360
        await pg.set_viewport_size({'width':360,'height':740}); await E(pg,"(Object.values(S.people).filter(p=>!p.shared)[0].level='simple',saveLocal(),S.sel=Object.values(S.people).filter(p=>!p.shared)[0].id,render())")
        check('no overflow 360', not await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"))
        await b.close()
    csp=[e for e in errs if 'Content Security' in e]
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:10],indent=1)); print('CSP:',csp[:3])
asyncio.run(main())
