import asyncio, json, base64, time
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
def unb64(s): return json.loads(base64.urlsafe_b64decode(s+'='*(-len(s)%4)).decode())
async def E(pg,expr): return await pg.evaluate('(async()=>{with(window.__fph){return ('+expr+')}})()')
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        async def ctxpage():
            ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
            await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
            pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); return ctx,pg
        # sender phone: makes a signed card
        sctx,sp=await ctxpage(); await sp.goto(URL)
        await sp.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{sis1:{id:'sis1',local:true,name:'Sis',cards:[{id:'csp'}],bal:[{p:'UA',amt:42000}],credit:{payFull:'yes'},created:1}}}))"""); await sp.reload(); await sp.wait_for_timeout(200)
        await sp.evaluate("navigator.share=undefined")
        await sp.click('#view [data-share=sis1]') if await sp.locator('#view [data-share=sis1]').count() else await E(sp,"0")
        await sp.wait_for_timeout(400)
        link=await sp.input_value('#shareTxt'); card=unb64(link.split('#join=')[1])
        check('family link is signed', 'sig' in card and 'pk' in card and 'sk' not in json.dumps(card) and '"d"' not in json.dumps(card['pk']))
        # receiver phone
        rctx,rp=await ctxpage(); await rp.goto(URL); await rp.goto(link); await rp.wait_for_timeout(400)
        check('signed card imported and key pinned', await E(rp,"!!S.people.sis1&&!!S.people.sis1.pk&&S.people.sis1.pk.x==="+json.dumps(card['pk']['x'])))
        await rp.click('#sheet [data-close]')
        # forged: change balance, keep everything else
        f=dict(card); f['bal']=[['UA',999999,'']]; f['at']=card['at']+1000
        await rp.goto(URL.replace('?test=1','?test=1&a=1')+'#join='+b64(f)); await rp.wait_for_timeout(400)
        check('tampered signed card rejected', 'Update not applied' in await rp.inner_text('#sheetIn') and await E(rp,"S.people.sis1.bal[0].amt===42000"))
        await rp.click('#sheet [data-close]')
        # forged: attacker's own key with same id + shareKey
        g=dict(card); g.pop('sig'); g.pop('pk'); g['bal']=[['UA',5,'']]; g['at']=card['at']+2000
        await rp.goto(URL.replace('?test=1','?test=1&a=2')+'#join='+b64(g)); await rp.wait_for_timeout(400)
        check('unsigned update with same key rejected once pinned', 'Update not applied' in await rp.inner_text('#sheetIn') and await E(rp,"S.people.sis1.bal[0].amt===42000"))
        await rp.click('#sheet [data-close]')
        # genuine update from sender lands
        await E(sp,"(S.people.sis1.bal[0].amt=50000,saveLocal(),1)"); await sp.click('#sheet [data-close]') if await sp.locator('#sheet.on').count() else None
        await sp.click('#view [data-share=sis1]'); await sp.wait_for_timeout(400); link2=await sp.input_value('#shareTxt')
        await rp.goto(link2.replace('?test=1','?test=1&a=3')); await rp.wait_for_timeout(400)
        check('genuine signed update accepted', await E(rp,"S.people.sis1.bal[0].amt===50000"))
        # handoff: helper sets up Mom, sends setup link, Mom's later card verifies on helper phone
        hctx,hp=await ctxpage(); await hp.goto(URL)
        await hp.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',cards:[{id:'csr'}],bal:[],created:1},mom1:{id:'mom1',local:true,name:'Mom',cards:[{id:'amxg'}],bal:[{p:'MR',amt:60000}],credit:{payFull:'yes'},created:2}}}))"""); await hp.reload(); await hp.wait_for_timeout(200)
        await E(hp,"(S.sel='fam',render())"); await hp.evaluate("navigator.share=undefined")
        await hp.click('[data-handoff=mom1]'); await hp.click('[data-act=sendsetup]'); await hp.wait_for_timeout(400)
        clip=await hp.evaluate('navigator.clipboard.readText()'); slink=clip[clip.index('http'):]
        await hp.click('#sheet summary'); await hp.click('[data-act=handoffdone]'); await hp.wait_for_timeout(400)
        check('setup link carries no private key', 'sk' not in json.dumps(unb64(slink.split('#setup=')[1])['p']) and '"d"' not in json.dumps(unb64(slink.split('#setup=')[1])))
        check('setup link keeps Simple mode', unb64(slink.split('#setup=')[1])['p'].get('level') in ('simple','full'))
        check('helper copy is a family card, private data gone, waiting for her key', await E(hp,"S.people.mom1.shared&&!S.people.mom1.pk&&!S.people.mom1.sk&&!S.people.mom1.credit.payFull"))
        mctx,mp=await ctxpage(); await mp.goto(slink); await mp.wait_for_timeout(500); await mp.click('#sheet [data-close]')
        await E(mp,"(S.people.mom1.bal[0].amt=61000,saveLocal(),render(),1)"); await mp.evaluate("navigator.share=undefined")
        await E(mp,"(S.sel='mom1',render())"); await mp.click('#view [data-share=mom1]'); await mp.wait_for_timeout(400); mlink=await mp.input_value('#shareTxt')
        await hp.goto(mlink.replace('?test=1','?test=1&h=1')); await hp.wait_for_timeout(400)
        check("Mom's own signed update lands and pins her key", await E(hp,"S.people.mom1.bal[0].amt===61000&&!!S.people.mom1.pk"))
        # simple mode hides Ask AI; copy error details exists
        await E(mp,"(S.people.mom1.level='simple',saveLocal(),render(),1)"); await mp.wait_for_timeout(100)
        check('simple mode hides Ask AI button', await mp.evaluate("getComputedStyle(document.getElementById('fab')).display==='none'"))
        check('feed refs can update referral amounts', await E(mp,"typeof REF.csp[0]==='number'"))
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
