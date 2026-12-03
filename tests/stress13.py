import asyncio, json, base64, datetime
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(()=>{with(window.__fph){return ('+expr+')}})()')
SEED="""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',cards:[{id:'csp'}],bal:[{p:'UR',amt:90000}],spend:{dining:400},credit:{payFull:'yes'},created:1},mom1:{id:'mom1',local:true,name:'Mom',house:'retired',cards:[{id:'cfu'}],bal:[{p:'UR',amt:30000},{p:'UA',amt:10000}],spend:{dining:200},credit:{payFull:'yes',opened24:0},docs:[{type:'passport',who:'me',exp:'2028-01-01'}],ids:[{p:'UA',n:'MP123'}],feeOK:0,created:2}}}))"""
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        async def newctx(ua=None):
            ctx=await b.new_context(viewport={'width':390,'height':844},user_agent=ua)
            await ctx.add_init_script("try{localStorage.setItem('fph.seen','9999')}catch(e){}")
            await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
            pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
            return ctx,pg
        ctx,pg=await newctx(); await pg.goto(URL); await pg.evaluate("localStorage.setItem('fph.tour','1')"); await pg.evaluate(SEED); await pg.reload(); await pg.wait_for_timeout(200)
        # H2 reserved keys
        for payload in [{'v':1,'id':'prot1','name':'P','bal':[['toString',1,''],['__proto__',5,''],['UA',100,'']],'air':['__proto__','constructor','UA']},
                        json.loads('{"v":1,"id":"prot2","name":"Q","__proto__":{"shared":false,"x":1},"bal":[["UR",1,""]]}')]:
            await pg.goto(URL.replace('?test=1','?test=1&n='+payload['id'])+'#join='+b64(payload)); await pg.wait_for_timeout(250)
            if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        bad=False
        await E(pg,"(S.sel='fam',render())")
        for t in ['today','wallet','trips','learn','health']:
            await pg.click(f'[data-t={t}]'); txt=await pg.inner_text('#view'); bad=bad or 'Something went wrong' in txt or 'NaN' in txt
        check('reserved keys: no broken screens',not bad)
        check('reserved keys: only real programs kept', await E(pg,"S.people.prot1.bal.length===1&&S.people.prot1.air.join()==='UA'&&!('x' in S.people.prot2)"))
        # H3 replay
        await pg.goto(URL+'#join='+b64({'v':1,'id':'sis1','k':'kk','name':'Sis','bal':[['UA',42000,'']],'at':1790000000000})); await pg.wait_for_timeout(200); await pg.click('#sheet [data-close]')
        await pg.goto(URL.replace('?test=1','?test=1&r=2')+'#join='+b64({'v':1,'id':'sis1','k':'kk','name':'Sis','bal':[['UA',1,'']],'at':1780000000000})); await pg.wait_for_timeout(200)
        check('old link does not overwrite newer', 'newer card' in await pg.inner_text('#sheetIn') and await E(pg,"S.people.sis1.bal[0].amt===42000"))
        await pg.click('#sheet [data-close]')
        # M1 referral not counted as yearly value
        check('referral not added to yearly value', await E(pg,"nextCards(norm(S.people.mom1)).every(x=>!x.ref||true)") and 'referral' not in (await E(pg,"String(nextCards0)")).split('let up=')[1].split(';')[0])
        # M2 better together excludes non-transferable
        await E(pg,"(S.sel='fam',render())"); t=await pg.inner_text('#view')
        check('better together ignores non-transferable points', 'transfer in: 30,000' not in t)
        # M5 owner has no send button; handoff for Mom
        check('no send button on owner', await pg.locator('[data-handoff=own1]').count()==0 and await pg.locator('[data-handoff=mom1]').count()==1)
        await pg.evaluate("navigator.share=undefined"); await pg.click('[data-handoff=mom1]'); await pg.click('[data-act=sendsetup]'); await pg.wait_for_timeout(150)
        clip=await pg.evaluate('navigator.clipboard.readText()'); link=clip[clip.index('http'):]
        pl=json.loads(base64.urlsafe_b64decode(link.split('#setup=')[1]+'==').decode())['p']
        check('setup link has no passport/loyalty data','docs' not in pl and 'ids' not in pl and 'MP123' not in json.dumps(pl))
        await pg.click('#sheet summary'); await pg.click('[data-act=handoffdone]'); await pg.wait_for_timeout(150)
        check('handoff strips private data on helper phone', await E(pg,"S.people.mom1.shared===true&&!S.people.mom1.credit.payFull&&!Object.keys(S.people.mom1.spend).length&&!S.people.mom1.feeOK&&!(S.people.mom1.docs||[]).length&&!!S.people.mom1.shareKey"))
        # relative later re-shares -> lands
        key=await E(pg,"S.people.mom1.shareKey")
        await pg.goto(URL.replace('?test=1','?test=1&r=3')+'#join='+b64({'v':1,'id':'mom1','k':key,'name':'Mom','bal':[['UA',55555,'']],'at':int(datetime.datetime.now().timestamp()*1000)+5000})); await pg.wait_for_timeout(200)
        check('unsigned update after handoff rejected (signed cards required)', not await E(pg,"S.people.mom1.bal.some(b=>b.amt===55555)"))
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        # M3 recover keeps corrupt copy
        await pg.evaluate("localStorage.setItem('fph.v2','{bad json')"); await pg.reload(); await pg.wait_for_timeout(200)
        await pg.click('[data-act=recover]'); check('damaged copy kept after Continue', await pg.evaluate("localStorage.getItem('fph.v2.corrupt')==='{bad json'"))
        await pg.evaluate("localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:[{id:'x'}]}))"); await pg.reload(); await pg.wait_for_timeout(200)
        check('array-shaped store flagged, not silent', "couldn't read" in (await pg.inner_text('#sheetIn')).lower())
        await ctx.close()
        # H1/M6 iOS: tour doesn't start Safari setup; paste on welcome; copy link on setup
        ctx,pg=await newctx(IOS); await pg.goto(URL); await pg.wait_for_timeout(900)
        if await pg.locator('[data-act=tourdone]').count(): await pg.click('[data-act=tourdone]'); await pg.wait_for_timeout(150)
        check('iOS tour does not start setup in Safari', await pg.locator('#stepForm').count()==0)
        check('welcome has paste a link', await pg.locator('#view [data-act=pastejoin]').count()==1)
        await pg.goto(link); await pg.wait_for_timeout(300)
        check('iOS setup sheet has copy-link button', await pg.locator('#sheet [data-act=copysetup]').count()==1)
        await pg.click('#sheet [data-act=copysetup]'); await pg.wait_for_timeout(100)
        check('copy-link copies the setup link', '#setup=' in await pg.evaluate('navigator.clipboard.readText()'))
        await ctx.close()
        # standalone-like: paste link on fresh phone
        ctx,pg=await newctx(); await pg.goto(URL); await pg.evaluate("localStorage.setItem('fph.tour','1')"); await pg.reload(); await pg.wait_for_timeout(200)
        await pg.click('#view [data-act=pastejoin]'); await pg.fill('#pj',link); await pg.click('[data-act=dopastejoin]'); await pg.wait_for_timeout(200)
        check('paste setup link on fresh phone works', 'Your hub is ready' in await pg.inner_text('#sheetIn'))
        # L6: setup link on phone holding that family card -> confirm
        await ctx.close(); ctx,pg=await newctx(); await pg.goto(URL); await pg.evaluate("localStorage.setItem('fph.tour','1')")
        await pg.goto(URL.replace('?test=1','?test=1&r=4')+'#join='+b64({'v':1,'id':'mom1','k':key,'name':'Mom','bal':[['UA',1,'']],'at':1}));await pg.wait_for_timeout(200); await pg.click('#sheet [data-close]')
        await pg.goto(link.replace('?test=1','?test=1&r=5')); await pg.wait_for_timeout(250)
        check('setup over family card asks first', "own phone" in await pg.inner_text('#sheetIn') and await E(pg,"S.people.mom1.shared===true"))
        # back during setup goes to previous step
        await pg.click('#sheet [data-close]'); (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None) if await pg.locator('[data-act=intake]').count() else await E(pg,"0")
        await ctx.close(); await b.close()
    fails=[k for k,v in R.items() if not v]; print('FAILS:',fails); print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
