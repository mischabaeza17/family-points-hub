import asyncio, json, base64, datetime, os
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html?test=1'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
def plus(d): return (datetime.date.today()+datetime.timedelta(days=d)).isoformat()
def b64(o): return base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
R={}
async def E(pg,expr): return await pg.evaluate('(()=>{with(window.__fph){return ('+expr+')}})()')
def check(k,v): R[k]=v; print(('PASS ' if v else 'FAIL ')+k)
BADFEED={'updated':'2099-01-01','deals':[{'f':'UR','t':'IHG','b':50},{'f':'UR','t':'HY','b':'<img src=x onerror="window.__x=1">','e':plus(10)},{'f':'UR','t':'VS','b':30,'e':plus(10),'note':'<img src=x onerror="window.__x=2">','url':'javascript:alert(1)'},'junk',None,{'f':'NOPE','t':'X','b':5,'e':plus(5)}],
 'news':[{'d':'bad'},{'d':plus(-1),'t':'<b onmouseover=1>Real news</b>','b':'<script>window.__x=3</script>','tags':['cur:UR'],'url':'javascript:alert(2)'}],'vals':{'UR':'9'},'fees':{'csp':-5}}
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        async def newctx(ua=None,w=390,h=844):
            ctx=await b.new_context(viewport={'width':w,'height':h},user_agent=ua,device_scale_factor=2)
            await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
            await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='http://localhost:8766')
            pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('dialog',lambda d:(errs.append('DIALOG '+d.message),asyncio.ensure_future(d.dismiss())))
            return ctx,pg
        # 1) malformed + malicious feed
        ctx,pg=await newctx()
        await ctx.route('**/feed.json',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(BADFEED)))
        await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{f1:{id:'f1',local:true,name:'Fran',cards:[{id:'csp'}],bal:[{p:'UR',amt:80000}],spend:{dining:400},credit:{payFull:'yes'},created:1}}}))""")
        await pg.reload(); await pg.wait_for_timeout(400)
        bad=False
        for t in ['today','wallet','trips','learn','health']:
            await pg.click(f'[data-t={t}]'); await pg.wait_for_timeout(60); bad=bad or ('Something went wrong' in await pg.inner_text('#view'))
        check('feed: no crash on malformed items',not bad)
        check('feed: no script ran',await pg.evaluate('window.__x===undefined'))
        await pg.click('[data-t=learn]'); v=await pg.inner_html('#view')
        check('feed: javascript: links dropped','javascript:' not in v)
        check('feed: escaped news kept', '&lt;b onmouseover' in v)
        check('feed: bad values ignored', await E(pg,"CUR.UR.c<5&&card('csp').fee===95"))
        await ctx.close()
        # 2) Freedom-only accuracy, Hyatt ratio, referral value
        ctx,pg=await newctx(); await pg.goto(URL)
        await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{ana1:{id:'ana1',local:true,name:'Ana',cards:[{id:'cfu'}],bal:[{p:'UR',amt:40000}],spend:{dining:300},credit:{payFull:'yes'},created:1},ben1:{id:'ben1',local:true,name:'Ben',cards:[{id:'csp'}],bal:[{p:'UR',amt:90000}],hot:['HY'],credit:{payFull:'yes'},created:2},cyy1:{id:'cyy1',shared:true,name:'Cy',cards:[{id:'csr'}],bal:[],created:3}}}))""")
        await pg.reload(); await pg.wait_for_timeout(200)
        await pg.click('[data-sel=ana1]'); await pg.click('[data-t=wallet]'); t=await pg.inner_text('#view'); await pg.click('[data-t=trips]'); t+=await pg.inner_text('#view')
        check('freedom-only: no transfer-bonus pitch','Bonuses exist for your points' not in t and 'Good timing if you have a booking ready' not in t)
        check('freedom-only: told it needs Sapphire','need a Sapphire or Ink Preferred' in t)
        check('freedom-only: UR valued at 1c', await E(pg,"cppFor(norm(S.people.ana1),'UR')===1"))
        check('referral valued by holder', await E(pg,"refInfo('cfu',S.people.ana1).v===100 && refInfo('csp',S.people.ben1).v>150"))
        await pg.click('[data-sel=ben1]'); await pg.click('[data-t=trips]'); t=await pg.inner_text('#view')
        check('csp: Hyatt 4:3 shown','Hyatt is 4:3 with your card' in t)
        check('csp: Reserve-holder tip','Cy has Sapphire Reserve' in t)
        check('bilt 2.0 in catalog', await E(pg,"['biltb','bilto','biltp'].every(id=>card(id))&&card('bilt').legacy===true"))
        check('legacy bilt never recommended', await E(pg,"locals().every(p=>!nextCards(p).some(x=>x.c.id==='bilt'))"))
        check('BA household 7', await E(pg,"POOL.AVIOS[1].includes('7 people')"))
        # 3) dialog a11y, back button, focus trap, card search
        await pg.click('[data-t=today]'); await pg.click('#view [data-act=remind]'); await pg.wait_for_timeout(80)
        check('dialog labelled', await pg.evaluate("document.getElementById('sheet').getAttribute('aria-labelledby')==='sheetTitle'&&!!document.getElementById('sheetTitle')"))
        inside=True
        for _ in range(40):
            await pg.keyboard.press('Tab'); inside=inside and await pg.evaluate("document.getElementById('sheetIn').contains(document.activeElement)")
        check('focus trapped in dialog',inside)
        await pg.go_back(); await pg.wait_for_timeout(150)
        check('back closes panel, stays on tab', not await pg.locator('#sheet.on').count() and await E(pg,"S.tab==='today'"))
        check('chips not tabs', await pg.locator('.chip[role=tab]').count()==0)
        check('coral button contrast >= 4.5', await pg.evaluate("""(()=>{const b=document.querySelector('.btn.coral');const c=getComputedStyle(b).backgroundColor.match(/\\d+/g).map(Number);const L=x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4};const l=.2126*L(c[0])+.7152*L(c[1])+.0722*L(c[2]);return 1.05/(l+.05)>=4.5})()"""))
        small=await pg.evaluate("[...document.querySelectorAll('#view button')].filter(x=>x.offsetParent&&x.getBoundingClientRect().height<43).map(x=>x.textContent.trim()).slice(0,5)")
        check('tap targets >= 44px (today)', len(small)==0 or print('small:',small))
        (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None); await pg.fill('#i-name','Zed')
        for _ in range(3): await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(60)
        await pg.fill('#cardq','delta'); await pg.wait_for_timeout(60)
        vis=await pg.evaluate("[...document.querySelectorAll('.opt[data-o=cards]')].filter(b=>b.style.display!=='none').map(b=>b.textContent)")
        check('card search filters', len(vis)>0 and all('Delta' in x for x in vis))
        await pg.keyboard.press('Enter'); check('enter in search does not advance', await pg.locator('#cardq').count()==1)
        check('quick setup includes credit step', await E(pg,"QUICK.includes(8)"))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(100)
        # 4) forged update + XSS join
        key=await E(pg,"(S.people.cyy1.shareKey='k1',saveLocal(),'k1')")
        forged=URL+'#join='+b64({'v':1,'id':'cyy1','k':'evil','name':'Cy<img src=x onerror=window.__x=9>','cards':['csr']})
        await pg.goto(forged.replace('?test=1','?test=1&r=1')); await pg.wait_for_timeout(250)
        check('forged update rejected', 'Update not applied' in await pg.inner_text('#sheetIn') and await E(pg,"S.people.cyy1.name==='Cy'"))
        xss=URL+'#join='+b64({'v':1,'id':'zz99','name':'<img src=x onerror=window.__x=8>','home':'<svg/onload=window.__x=7>','ints':['<img src=x onerror=window.__x=6>'],'ideas':[['<img src=x onerror=window.__x=5>','x']]})
        await pg.goto(xss); await pg.wait_for_timeout(250); await pg.click('#sheet [data-close]')
        await pg.click('[data-sel=fam]') if await pg.locator('[data-sel=fam]').count() else None
        await pg.wait_for_timeout(100); check('join link XSS blocked', await pg.evaluate('window.__x===undefined'))
        # 5) helper handoff link
        await pg.goto(URL); await pg.wait_for_timeout(150)
        await E(pg,"(S.sel='fam',render())")
        await pg.evaluate("navigator.share=undefined")
        await pg.click('[data-handoff=ben1]'); await pg.click('[data-act=sendsetup]'); await pg.wait_for_timeout(150)
        clip=await pg.evaluate('navigator.clipboard.readText()'); link=clip[clip.index('http'):]
        check('setup link made', '#setup=' in link)
        await ctx.close()
        ctx,pg=await newctx(IOS); await pg.goto(link); await pg.wait_for_timeout(300)
        st=await pg.inner_text('#sheetIn')
        check('setup link: hub ready on new phone', 'Your hub is ready' in st and await E(pg,"Object.values(S.people).some(p=>p.name==='Ben'&&!p.shared&&p.cards.some(c=>c.id==='csp'))"))
        check('setup link: iPhone next step shown','Add to Home Screen' in st)
        await ctx.close()
        # 6) fresh phone join + iOS welcome + restore from file
        ctx,pg=await newctx(IOS); await pg.goto(URL); await pg.wait_for_timeout(200)
        check('iOS Safari: install-first card','Step 1 on iPhone' in await pg.inner_text('#view'))
        await pg.click('[data-act=installed]'); check('iOS: can skip to Safari setup','Step 1 on iPhone' not in await pg.inner_text('#view'))
        await pg.goto(URL+'#join='+b64({'v':1,'id':'mm11','k':'q','name':'Mom','cards':['amxp']})); await pg.wait_for_timeout(250)
        check('fresh join: set up mine prompt', await pg.locator('#sheet [data-act=intake]').count()==1)
        await pg.click('#sheet [data-close]')
        bk={'app':'family-points-hub','schema':3,'people':{'ros1':{'id':'ros1','local':True,'name':'Rosa','cards':[{'id':'csr'}],'bal':[]}}}
        open('/tmp/bk.json','w').write(json.dumps(bk))
        await pg.evaluate("document.querySelector('[data-act=import]')||null")
        await E(pg,"(S.sel='fam',render())"); await pg.evaluate("document.dispatchEvent(new Event('x'))")
        await pg.evaluate("(()=>{const b=document.createElement('button');b.dataset.act='import';b.id='tmpimp';document.body.appendChild(b)})()"); await pg.click('#tmpimp')
        await pg.set_input_files('#imp-f','/tmp/bk.json'); await pg.wait_for_timeout(200); await pg.click('[data-act=doimport]'); await pg.wait_for_timeout(200)
        check('restore from file', await E(pg,"!!S.people.ros1&&S.people.ros1.name==='Rosa'"))
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); check('no overflow',not ow)
        await ctx.close()
        # 7) small Android screen pass
        ctx,pg=await newctx('Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131 Mobile Safari/537.36',360,740)
        await pg.goto(URL); await pg.wait_for_timeout(200)
        check('android: no iOS card','Step 1 on iPhone' not in await pg.inner_text('#view'))
        await pg.screenshot(path='/home/claude/tests/120_android_welcome.png')
        await ctx.close(); await b.close()
    fails=[k for k,v in R.items() if not v]
    print('FAILS:',fails); print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
