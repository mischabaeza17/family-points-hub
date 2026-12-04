"""Card applications: Quick add (applied / approved / denied / arrived / autopay / used credit),
the Wallet checklist, status buttons, completed list, reminders, recs, privacy and data cleanup."""
import asyncio, datetime
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html?test=1'
T=datetime.date.today().isoformat()
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)

async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844})
        await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(300)
        await pg.evaluate("""localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{
          a1:{id:'a1',local:true,name:'Ana',level:'full',cards:[{id:'amxg',opened:'2025-01'}],bal:[{p:'MR',amt:40000}],created:Date.now()},
          b1:{id:'b1',local:true,name:'Ben',level:'simple',cards:[],created:Date.now()}},sel:'a1'}))""")
        await pg.reload(); await pg.wait_for_timeout(500)
        P="(t)=>window.__fph.quickParse(t,window.__fph.people())"
        async def qp(t): return await pg.evaluate(P,t)

        r=await qp('Applied for Chase Sapphire Preferred today')
        check('"applied for" → waiting application, not a signup', len(r['apps'])==1 and r['apps'][0]['st']=='pending' and r['apps'][0]['cardId']=='csp' and not r['signups'])
        r=await qp('Got denied for the Capital One Venture X')
        check('"denied" → denied application', r['apps'] and r['apps'][0]['st']=='denied' and not r['signups'])
        r=await qp('Approved for CSR, 125k Chase Sapphire Reserve bonus')
        check('"approved" still a signup (card + bonus)', r['signups'] and r['signups'][0]['cardId']=='csr' and not r['apps'])
        r=await qp('Used my Resy credit on the Amex Gold')
        check('"used my Resy credit" → credit, no signup/balance', r['credits'] and r['credits'][0]['k']=='amxg.resy' and not r['signups'] and not r['balances'])
        r=await qp('Applied for the Amex Platinum, 175k bonus after 8000 spend')
        check('application with bonus words stays an application', r['apps'] and not r['signups'] and not r['balances'])

        # Save a pending application via Quick add UI
        await pg.evaluate("window.__fph.quickAddSheet('Applied for Chase Sapphire Preferred today')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        check('render shows application card with status + date', await pg.locator('#qa-st-0').count()==1 and await pg.locator('#qa-d-0').count()==1)
        await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        apps=await pg.evaluate("window.__fph.S.people.a1.apps")
        check('pending application saved, card NOT added yet', len(apps)==1 and apps[0]['st']=='pending' and apps[0]['d']==T and not await pg.evaluate("window.__fph.S.people.a1.cards.some(c=>c.id==='csp')"))
        tl=await pg.evaluate("window.__fph.timelineItems(window.__fph.norm(window.__fph.S.people.a1)).map(e=>e.title)")
        check('reminder to check status', any('Check your Chase Sapphire Preferred application' in t for t in tl))

        # Wallet UI: approve via button
        await pg.click('[data-t=wallet]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#sec-apps')
        check('Wallet shows Card applications with Waiting status', 'Card applications' in t and 'Waiting' in t and 'Chase Sapphire Preferred' in t)
        await pg.click('[data-appst$=":approved"]'); await pg.wait_for_timeout(250)
        a=await pg.evaluate("window.__fph.S.people.a1.apps[0]")
        held=await pg.evaluate("window.__fph.S.people.a1.cards.find(c=>c.id==='csp')")
        check('approve → status approved, card added with this month opened', a['st']=='approved' and a['at']==T and held and held.get('opened')==T[:7])
        t=await pg.inner_text('#sec-apps')
        check('approved checklist shows 4 steps + Add bonus', t.count('☐')==4 and 'Add bonus' in t)
        ids=await pg.evaluate("window.__fph.recs(window.__fph.norm(window.__fph.S.people.a1)).map(r=>r.id)")
        check('"finish setting up" rec appears', any(i.startswith('app-') for i in ids))
        # tick steps
        await pg.click('[data-appstep$=":active"]'); await pg.wait_for_timeout(150)
        await pg.click('[data-appstep$=":autopay"]'); await pg.wait_for_timeout(150)
        st=await pg.evaluate("window.__fph.S.people.a1.apps[0].steps")
        check('ticking steps saves them', st.get('active') and st.get('autopay'))
        await pg.click('[data-appstep$=":autopay"]'); await pg.wait_for_timeout(150)
        check('tap again un-ticks', not await pg.evaluate("window.__fph.S.people.a1.apps[0].steps.autopay"))
        # Quick add: setup step + bonus counts automatically
        await pg.evaluate("window.__fph.quickAddSheet('Set up autopay on my Sapphire Preferred')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        check('Quick add recognises a checklist step', 'Checklist: Chase Sapphire Preferred' in await pg.inner_text('#qaOut'))
        await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        check('step saved from text', await pg.evaluate("window.__fph.S.people.a1.apps[0].steps.autopay===true"))
        await pg.evaluate("""(()=>{const p=window.__fph.S.people.a1;p.bonus=(p.bonus||[]).concat([{card:'csp',spend:4000,by:'2027-03-01',pts:60000,spent:0,done:false}]);p.apps[0].steps.wallet=true;window.__fph.saveLocal();window.__fph.render()})()""")
        await pg.wait_for_timeout(200)
        a_open=await pg.evaluate("window.__fph.appOpen(window.__fph.norm(window.__fph.S.people.a1),window.__fph.S.people.a1.apps[0])")
        check('all steps done (bonus counted from tracker) → moves to completed', not a_open)
        t=await pg.inner_text('#sec-apps')
        check('completed list shows it', 'Completed (1)' in t and 'No open applications' in t)
        await pg.click('#sec-apps details summary'); await pg.wait_for_timeout(100)
        await pg.click('[data-appreopen]'); await pg.wait_for_timeout(200)
        check('reopen brings it back (still complete → stays completed unless steps remain)', 'Completed (1)' in await pg.inner_text('#sec-apps'))

        # Add + deny via the + Add form
        await pg.click('[data-act=appadd]'); await pg.wait_for_timeout(150)
        await pg.select_option('#ap-c','vx'); await pg.select_option('#ap-s','denied')
        await pg.click('#appForm button[type=submit]'); await pg.wait_for_timeout(250)
        d=await pg.evaluate("window.__fph.S.people.a1.apps.find(a=>a.card==='vx')")
        check('form adds a denied application', d and d['st']=='denied' and d['at']==T)
        check('denied card not added to wallet', not await pg.evaluate("window.__fph.S.people.a1.cards.some(c=>c.id==='vx')"))
        tl=await pg.evaluate("window.__fph.timelineItems(window.__fph.norm(window.__fph.S.people.a1)).map(e=>e.title)")
        check('reconsideration reminder for denial', any('reconsider your Capital One Venture X' in t for t in tl))
        t=await pg.inner_text('#sec-apps')
        check('denied shows its 2 steps', 'Read the letter' in t and 'reconsideration line' in t)
        await pg.click('[data-appdone^="'+d['id']+'"]'); await pg.wait_for_timeout(200)
        check('Move to completed works', 'Completed (2)' in await pg.inner_text('#sec-apps'))
        # remove
        await pg.click('#sec-apps details summary'); await pg.wait_for_timeout(100)
        n0=await pg.evaluate("window.__fph.S.people.a1.apps.length")
        await pg.click('[data-appreopen="'+d['id']+'"]'); await pg.wait_for_timeout(200)
        await pg.click('[data-appdel="'+d['id']+'"]'); await pg.wait_for_timeout(200)
        check('Remove deletes the application', await pg.evaluate("window.__fph.S.people.a1.apps.length")==n0-1)

        # Used-credit from text marks it used
        await pg.evaluate("window.__fph.quickAddSheet('Used my Uber credit on the Amex Gold')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        check('credit marked used from text', await pg.evaluate("window.__fph.credList(window.__fph.norm(window.__fph.S.people.a1)).find(x=>x.k==='amxg.uber').used"))

        # Signup from text also creates an approved application with checklist
        await pg.evaluate("window.__fph.quickAddSheet('Just opened the Citi Strata Premier, spend 4000 for 60k bonus')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        sp=await pg.evaluate("window.__fph.S.people.a1.apps.find(a=>a.card==='csprem')")
        check('signup also adds approved application', sp and sp['st']=='approved')

        # Simple mode: no Wallet checklist, but reminders still flow to timeline
        await pg.evaluate("""(()=>{const p=window.__fph.S.people.b1;p.apps=[{id:'z1',card:'csp',d:'2026-11-01',st:'pending',steps:{}}];window.__fph.saveLocal();window.__fph.S.sel='b1';window.__fph.S.tab='today';window.__fph.render()})()""")
        await pg.wait_for_timeout(200)
        tl=await pg.evaluate("window.__fph.timelineItems(window.__fph.norm(window.__fph.S.people.b1)).map(e=>e.title+'|'+e.date)")
        check('simple-mode person gets overdue status reminder dated today', any(t.startswith('Check your Chase Sapphire Preferred application|'+T) for t in tl))

        # Privacy + cleanup
        fc=await pg.evaluate("window.__fph.familyCard(window.__fph.norm(window.__fph.S.people.a1))")
        check('family card has no applications', 'apps' not in fc and 'reconsider' not in fc)
        await pg.evaluate("""(()=>{const p=window.__fph.S.people.a1;p.apps=[{id:'ok',card:'csp',d:'2026-11-01',st:'approved',steps:{active:true,evil:'x'}},{card:'<x>',d:'2026-11-01',st:'pending'},{card:'csr',d:'nope',st:'pending'},{card:'csr',d:'2026-11-01',st:'hacked'}];window.__fph.saveLocal()})()""")
        await pg.reload(); await pg.wait_for_timeout(500)
        q=await pg.evaluate("window.__fph.norm(window.__fph.S.people.a1).apps")
        check('bad saved applications cleaned on load', len(q)==1 and q[0]['steps']=={'active':True})

        # layout
        await pg.evaluate("(window.__fph.S.sel='a1',window.__fph.S.tab='wallet',window.__fph.render())"); await pg.wait_for_timeout(200)
        check('no horizontal overflow at 390px', await pg.evaluate("document.documentElement.scrollWidth<=window.innerWidth+1"))
        small=await pg.evaluate("[...document.querySelectorAll('#sec-apps button')].filter(b=>b.offsetParent&&b.getBoundingClientRect().height<44).length")
        check('application buttons are 44px tall', small==0)
        check('no page errors', not errs)
        await b.close()
    fails=[k for k,v in R.items() if not v]
    print('FAILS:',fails,'ERRORS:',errs)
    print('\nstress29 (card applications) '+('PASSED' if not fails and not errs else 'FAILED'))
asyncio.run(main())
