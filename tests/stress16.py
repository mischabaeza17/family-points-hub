import asyncio, json, base64
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(async()=>{with(window.__fph){return ('+expr+')}})()')
STMT='''CHASE SAPPHIRE PREFERRED
Customer service 1-800-432-3117
Account ending in 4417
Miguel Baeza, 123 Main St, Austin TX 78701
Previous balance $2,140.12   New balance $1,234.56
11/03 ATMOS ENERGY 6700 $67.00
11/05 DELTA DENTAL INS 1212 $45.10
11/08 HILTON GARDEN INN AUSTIN TX 78701 $189.00
11/12 SOUTHWEST GAS $40.00
11/15 Transferred to World of Hyatt 20,000
ULTIMATE REWARDS SUMMARY
Previous points balance 60,120
Points earned this period 2,340
Total points available 62,460'''
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        mk=await b.new_page()
        await mk.set_content('<pre style="font:15px Arial;padding:30px">'+STMT+'</pre>'); await mk.pdf(path='/tmp/stmt2.pdf')
        await mk.set_viewport_size({'width':420,'height':420}); await mk.set_content('<div style="font:30px Arial;padding:30px;background:#fff">Delta SkyMiles<br><span style="font-size:22px">Miles balance</span><br><b>48,210</b></div>'); await mk.screenshot(path='/tmp/dl.png')
        open('/tmp/fake.png','wb').write(b'not really a png')
        open('/tmp/bad.pdf','wb').write(b'%PDF-1.4 garbage')
        await mk.close()
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL); await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',cards:[{id:'csp'}],bal:[{p:'UR',amt:50000}],created:1700000000000,updated:1700000000000}}}))"""); await pg.reload(); await pg.wait_for_timeout(200)
        # unit-level detection checks
        d=await E(pg,"(()=>{const r=['Delta Dental 1212 claims paid','Southwest Gas account 445566','Atmos Energy bill 6700','United Healthcare member 778899','Hilton Garden Inn Austin TX 78701'].map(t=>detectText(t).bal.length);return r})()") if False else None
        await pg.click('[data-t=trips]'); await pg.click('#view [data-act=easyimport]'); await pg.wait_for_timeout(100)
        await pg.set_input_files('#smart-f','/tmp/stmt2.pdf')
        for i in range(60):
            await pg.wait_for_timeout(500)
            if await pg.locator('#smartForm').count() or 'No balances' in await pg.inner_text('#smartOut') or "Couldn't" in await pg.inner_text('#smartOut'): break
        rows=await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sp]')].map(s=>({k:s.value,a:document.getElementById('sa-'+s.dataset.sp).value,c:document.querySelector('[data-sb=\"'+s.dataset.sp+'\"]').checked}))")
        cards=await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sc]')].map(c=>c.dataset.sc)")
        print('rows',rows,'cards',cards)
        check('statement: only Ultimate Rewards found', [r['k'] for r in rows]==['UR'])
        check('statement: total (62,460) not previous balance', rows and rows[0]['a'].replace(',','')=='62460' and rows[0]['c'])
        check('statement: no Delta/Atmos/Hilton/Hyatt/Southwest false hits', not any(r['k'] in ('DL','AS','HH','HY','WN') for r in rows))
        check('statement: no Hyatt card from a transfer line', 'hy' not in cards)
        check('source line shown', 'total points available' in (await pg.inner_text('#smartOut')).lower())
        check('shows current hub balance for comparison', 'Now 50,000 in your hub' in await pg.inner_text('#smartOut'))
        await pg.click('[data-act=smartapply]'); await pg.wait_for_timeout(200)
        check('saved 62,460', await E(pg,"S.people.own1.bal.find(b=>b.p==='UR').amt===62460"))
        # label/number on separate lines (typical app screenshot)
        await pg.click('#view [data-act=easyimport]'); await pg.set_input_files('#smart-f',['/tmp/dl.png','/tmp/fake.png','/tmp/bad.pdf'])
        for i in range(90):
            await pg.wait_for_timeout(500)
            if await pg.locator('#smartForm').count() or "Couldn't" in await pg.inner_text('#smartOut'): break
        rows=await pg.evaluate("[...document.querySelectorAll('#smartForm [data-sp]')].map(s=>({k:s.value,a:document.getElementById('sa-'+s.dataset.sp).value}))")
        t=await pg.inner_text('#smartOut'); print('rows2',rows)
        check('app screenshot: Delta 48,210 found', any(r['k']=='DL' and r['a'].replace(',','')=='48210' for r in rows))
        check('bad files reported, no crash', 'fake.png' in t and 'bad.pdf' in t)
        await pg.click('#sheet [data-close]')
        # card-name precision
        res=await E(pg,"[detectText('Delta SkyMiles Platinum American Express Card').cards, detectText('Capital One Venture X Rewards').cards, detectText('The Platinum Card from American Express').cards, detectText('Chase Sapphire Reserve and Chase Freedom Unlimited').cards]")
        print('cards',res)
        check('Delta Platinum is not Amex Platinum', 'amxp' not in res[0])
        check('Venture X is not also Venture', res[1]==['vx'])
        check('Amex Platinum still detected', 'amxp' in res[2])
        check('two Chase cards detected', sorted(res[3])==['csr','cfu'] or sorted(res[3])==['cfu','csr'])
        hits=await E(pg,"['Delta Dental 1212 claims paid','Southwest Gas account 445566 balance','Atmos Energy bill 6700','United Healthcare member 778899','Hilton Garden Inn Austin TX 78701'].map(t=>detectText(t).bal.length)")
        check('bill/brand names never become balances', hits==[0,0,0,0,0])
        # restore keeps newer, tip & label accuracy, retiree large text
        bk={'app':'family-points-hub','schema':3,'people':{'own1':{'id':'own1','local':True,'name':'Miguel','cards':[{'id':'csp'}],'bal':[{'p':'UR','amt':1}],'updated':1700000000000}}}
        await pg.evaluate("(t)=>{const b=document.createElement('button');b.dataset.act='import';b.id='ti';document.body.appendChild(b)}",None); await pg.click('#ti'); await pg.fill('#imp',json.dumps(bk)); await pg.click('[data-act=doimport]'); await pg.wait_for_timeout(200)
        check('restore keeps newer data', await E(pg,"S.people.own1.bal.find(b=>b.p==='UR').amt===62460") and 'Kept the newer version' in await pg.inner_text('#sheetIn'))
        await pg.click('#sheet [data-close]')
        check('Strata Premier not in Global Entry tip', await E(pg,"!tipsFor(norm({id:'zz12',cards:[{id:'csprem'}],bal:[]})).some(t=>/Global Entry/.test(t))"))
        await pg.click('[data-t=wallet]'); check('bills category labeled streaming', 'Streaming services' in await pg.inner_text('#view'))
        await E(pg,"(S.people.own1.house='retired',saveLocal(),render(),1)")
        check('retiree gets large text by default', await pg.evaluate("document.documentElement.classList.contains('lg')"))
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
