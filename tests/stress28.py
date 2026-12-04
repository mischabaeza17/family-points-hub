"""Competitor-gap features: card open dates + automatic Chase 5/24 with next-slot date,
card credits checklist (mark used, hide, resets, reminders, feed override), award-search
help on trips, points value trend, own point values, pasted booking confirmations,
out-of-date balance nudge, setup month-opened fields, and nothing leaks into family cards."""
import asyncio, datetime
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'
T=datetime.date.today()
def plus(d): return (T+datetime.timedelta(days=d)).isoformat()
def mon(k):  # month k months ago, 'YYYY-MM'
    y,m=T.year,T.month-k
    while m<=0: m+=12; y-=1
    return f'{y}-{m:02d}'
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
        old=int((datetime.datetime.now()-datetime.timedelta(days=150)).timestamp()*1000)
        # 6 personal cards opened in the window (one business card that must not count), Amex Platinum + Gold for credits
        cards=[{'id':'amxp','opened':mon(23),'feeMonth':3},{'id':'amxg','opened':mon(20)},{'id':'csp','opened':mon(14)},{'id':'cfu','opened':mon(10)},
               {'id':'vx','opened':mon(6)},{'id':'bcp','opened':mon(2)},{'id':'cip','opened':mon(1)},{'id':'hh','opened':mon(30)}]
        await pg.evaluate("""(a)=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{
          a1:{id:'a1',local:true,name:'Ana',level:'full',cards:a.cards,credit:{opened24:2,payFull:'yes'},spend:{dining:600,grocery:500},
              bal:[{p:'UR',amt:80000,u:a.old},{p:'AA',amt:30000,u:a.old},{p:'MR',amt:50000}],balUpdated:a.old,created:a.old,
              trips:[{dest:'Lisbon',start:a.trip}],home:'AUS'},
          b1:{id:'b1',local:true,name:'Ben',level:'simple',cards:[{id:'amxg'}],bal:[{p:'DL',amt:20000}],created:Date.now()}
        },sel:'a1'}))""",{'cards':cards,'old':old,'trip':plus(60)})
        await pg.reload(); await pg.wait_for_timeout(600)

        # ---- A: 5/24 from open dates
        n=await pg.evaluate("window.__fph.n524(window.__fph.S.people.a1)")
        check('5/24 counts dated personal cards, skips business + >24mo', n['dated']==6 and n['n']==6)
        check('typed check-in count does not lower the dated count', n['typed']==2)
        y,m=map(int,mon(20).split('-')); m+=25
        while m>12: m-=12; y+=1
        check('next slot = 2nd-oldest counted card + 25 months', n['next']==f'{y}-{m:02d}-01')
        await pg.click('[data-t=wallet]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view')
        check('wallet shows 5/24 line with next slot', 'Chase 5/24: 6/5' in t and 'next slot opens around' in t)
        check('wallet shows opened month on a card', 'opened ' in t)
        nc=await pg.evaluate("window.__fph.nextCards(window.__fph.S.people.a1).map(x=>x.c.bank)")
        check('no Chase card suggested at 6/24', 'Chase' not in nc)

        # Edit cards: month inputs exist, changing one updates the count
        await pg.click('[data-act=cards]'); await pg.wait_for_timeout(150)
        check('cards form has month-opened inputs', await pg.locator('#sheet input[type=month][data-op]').count()==8)
        await pg.fill('#op-bcp',''); await pg.fill('#op-amxp',mon(40))
        await pg.click('#cardsForm button[type=submit]'); await pg.wait_for_timeout(250)
        n=await pg.evaluate("window.__fph.n524(window.__fph.S.people.a1)")
        check('clearing/moving open months recounts (6 → 4)', n['dated']==4 and n['next']=='')

        # ---- B: credits checklist
        t=await pg.inner_text('#view')
        check('Card credits section on Wallet', 'Card credits' in t and 'Resy restaurants' in t and 'left this period' in t)
        L=await pg.evaluate("window.__fph.credList(window.__fph.S.people.a1).length")
        check('credits listed for Platinum + Gold (+ Venture X)', L==await pg.evaluate("window.__fph.CREDITS.amxp.length+window.__fph.CREDITS.amxg.length+window.__fph.CREDITS.vx.length"))
        k='amxg.uber'
        await pg.click(f'[data-cred="{k}"]'); await pg.wait_for_timeout(200)
        used=await pg.evaluate(f"window.__fph.credList(window.__fph.S.people.a1).find(x=>x.k==='{k}').used")
        check('Mark used sticks for this period', used)
        check('button flips to Used', 'Used ✓' in await pg.inner_text(f'[data-cred="{k}"]'))
        nextmonth=await pg.evaluate("(()=>{const d=new Date();return window.__fph.credPeriod('m',0,new Date(d.getFullYear(),d.getMonth()+1,2)).id})()")
        cur_id=await pg.evaluate("window.__fph.S.people.a1.cu['amxg.uber']")
        check('a used monthly credit resets next month (period ids differ)', cur_id and cur_id!=nextmonth)
        await pg.click(f'[data-cred="{k}"]'); await pg.wait_for_timeout(150)
        check('tap again un-marks', not await pg.evaluate(f"window.__fph.credList(window.__fph.S.people.a1).find(x=>x.k==='{k}').used"))
        await pg.click('[data-credhide="amxp.lulu"]'); await pg.wait_for_timeout(150)
        t=await pg.inner_text('#view')
        check('hide removes a credit and offers Show all', 'lululemon' not in t and '1 hidden' in t)
        await pg.click('[data-credshow]'); await pg.wait_for_timeout(150)
        check('Show all brings it back', 'lululemon' in await pg.inner_text('#view'))
        # periods
        p=await pg.evaluate("""(()=>{const f=window.__fph.credPeriod;return{
            q:f('q',0,new Date(2027,4,20)),h:f('h',0,new Date(2027,8,1)),y:f('y',0,new Date(2027,1,1)),
            cm:f('cm',3,new Date(2027,1,10)),cm2:f('cm',3,new Date(2027,3,1)),m:f('m',0,new Date(2027,1,28))}})()""")
        check('quarter period Apr–Jun ends Jun 30', p['q']['id']=='2027-Q2' and p['q']['end']=='2027-06-30')
        check('half-year Jul–Dec ends Dec 31', p['h']['id']=='2027-H2' and p['h']['end']=='2027-12-31')
        check('card-member year uses fee month', p['cm']['id']=='2026-CM3' and p['cm']['end']=='2027-02-28' and p['cm2']['id']=='2027-CM3')
        check('last day of month reports 1 day left', p['m']['left']==1 and p['m']['end']=='2027-02-28')
        # feed override replaces a card's credits, malformed rows dropped
        ok=await pg.evaluate("""window.__fph.applyFeed({updated:'2099-01-01',credits:{amxg:[['uber','Uber Cash',10,'m'],['bad','<b>x</b>',5,'m'],['neg','Neg',-1,'m'],['cad','Bad cadence',5,'weekly']]}})""")
        check('feed credits override applied, bad rows dropped', ok and await pg.evaluate("window.__fph.CREDITS.amxg.length")==1)

        # ---- G: stale balances → rec with Update button
        await pg.click('[data-t=today]'); await pg.wait_for_timeout(200)
        recs=await pg.evaluate("(()=>{const h=document.querySelectorAll('.rec h3');return[...h].map(x=>x.textContent)})()")
        allrecs=await pg.evaluate("window.__fph.S.people.a1 && window.__fph.staleBals(window.__fph.S.people.a1).map(x=>x.b.p)")
        check('stale balances detected (UR, AA, MR via balUpdated)', sorted(allrecs)==['AA','MR','UR'])
        # update one balance via the form → it is no longer stale
        await pg.click('[data-t=trips]'); await pg.wait_for_timeout(150)
        await pg.click('[data-act=bal]'); await pg.wait_for_timeout(150)
        await pg.fill('[data-bi="0"]','81000'); await pg.click('#balForm button[type=submit]'); await pg.wait_for_timeout(250)
        st=await pg.evaluate("window.__fph.staleBals(window.__fph.S.people.a1).map(x=>x.b.p)")
        check('changing a balance stamps it fresh (UR no longer stale)', 'UR' not in st and 'AA' in st)

        # ---- C: award help on upcoming trip
        t=await pg.inner_text('#view')
        check('Find award seats on upcoming trip', 'Find award seats' in t)
        await pg.click('details.award summary'); await pg.wait_for_timeout(100)
        t=await pg.inner_text('#view')
        check('award help lists tools + family programs + search line', 'Seats.aero' in t and 'American AAdvantage' in t and 'Delta SkyMiles' in t and 'AUS → Lisbon' in t)
        hrefs=await pg.evaluate("[...document.querySelectorAll('details.award a')].map(a=>a.href+'|'+a.rel)")
        check('award links are https + noopener', all(h.startswith('https://') and 'noopener' in h for h in hrefs))

        # ---- E: own point values
        await pg.click('[data-t=wallet]'); await pg.wait_for_timeout(150)
        before=await pg.evaluate("window.__fph.balValue(window.__fph.S.people.a1)")
        await pg.click('[data-act=myvals]'); await pg.wait_for_timeout(150)
        await pg.fill('#mv-UR','1.0'); await pg.fill('#mv-MR','abc')
        await pg.click('#valsForm button[type=submit]'); await pg.wait_for_timeout(200)
        mc=await pg.evaluate("window.__fph.S.people.a1.myCpp")
        after=await pg.evaluate("window.__fph.balValue(window.__fph.S.people.a1)")
        check('own value saved; junk ignored', mc=={'UR':1.0})
        check('own value lowers total', after<before)
        check('button shows own values in use', 'Using your own point values' in await pg.inner_text('#view'))

        # ---- D: value trend (seed two weeks of history)
        await pg.evaluate("""(()=>{const p=window.__fph.S.people.a1;p.hist=[{d:'2026-10-04',s:50,v:1500},{d:'2026-10-11',s:52,v:1700}];window.__fph.saveLocal();window.__fph.render()})()""")
        await pg.click('[data-t=today]'); await pg.wait_for_timeout(300)
        check('trend line shows under the total', await pg.locator('.ticket .trend svg polyline').count()==1 and 'since' in await pg.inner_text('.ticket .trend'))
        h=await pg.evaluate("window.__fph.S.people.a1.hist.slice(-1)[0]")
        check('weekly snapshot stores value', isinstance(h.get('v'),(int,float)))

        # ---- F: paste a confirmation
        flight="""Your trip is confirmed! Confirmation code: QX7P2L
        AUS → LHR  Depart Fri, Mar 12, 2027 6:15 PM
        LHR → AUS  Return Sun, Mar 21, 2027"""
        r=await pg.evaluate("(t)=>window.__fph.quickParse(t,window.__fph.people())",flight)
        check('flight confirmation → trip LHR with start + nights', r['trips'] and r['trips'][0]['dest']=='LHR' and r['trips'][0]['start']=='2027-03-12' and r['trips'][0]['nights']==9)
        hotel="""Reservation confirmed. Hotel: Hilton Garden Inn Denver Downtown
        Check-in: April 3, 2027   Check-out: April 6, 2027"""
        r=await pg.evaluate("(t)=>window.__fph.quickParse(t,window.__fph.people())",hotel)
        check('hotel confirmation → trip with 3 nights', r['trips'] and r['trips'][0]['dest'].startswith('Hilton Garden Inn Denver') and r['trips'][0]['nights']==3)
        r=await pg.evaluate("(t)=>window.__fph.quickParse(t,window.__fph.people())","Booked Maui for june 10, 7 nights")
        check('plain-English trip still parsed the old way', r['trips'] and r['trips'][0]['dest']=='Maui' and r['trips'][0]['nights']==7)
        r=await pg.evaluate("(t)=>window.__fph.quickParse(t,window.__fph.people())","Your confirmation number is 12345. Thanks!")
        check('confirmation without place/dates adds no trip', not r['trips'])
        d=await pg.evaluate("window.__fph.qpAllDates('depart 13 may 2027, return 05/20/2027, old 2001-01-01')")
        check('date finder handles 13 May / 05/20/2027 and skips old dates', d==['2027-05-13','2027-05-20'])
        # Quick add of a new card stamps this month as opened
        await pg.evaluate("window.__fph.quickAddSheet('Just opened Citi Strata Premier, spend 4000 for 60k bonus')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        if await pg.locator('[data-act=quicksave]').count():
            await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        c=await pg.evaluate("window.__fph.S.people.a1.cards.find(c=>c.id==='csprem')")
        check('quick-added card gets this month as opened', c and c.get('opened')==T.strftime('%Y-%m'))

        # ---- Recs: credits ending soon (force: pretend all monthly credits have 1 day left by testing rec text exists when relevant)
        has=await pg.evaluate("(()=>{const p=window.__fph.norm(window.__fph.S.people.a1);return window.__fph.credList(p).some(x=>!x.used&&x.per.left<=7&&x.cad==='m')})()")
        ids=await pg.evaluate("window.__fph.recs(window.__fph.norm(window.__fph.S.people.a1)).map(r=>r.id)")
        check('credits rec present exactly when a monthly credit ends within 7 days', any(i.startswith('cred-') for i in ids)==has)
        check('stale-balance rec present', any(i.startswith('stale-') for i in ids))

        # ---- Simple mode person: still simple, credits only via reminders
        await pg.evaluate("(window.__fph.S.sel='b1',window.__fph.S.tab='today',window.__fph.render())"); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view')
        check('simple mode has no credits checklist or trend', 'Card credits' not in t and await pg.locator('.trend').count()==0)

        # ---- Setup: month-opened fields appear for picked cards on the credit step
        await pg.evaluate("window.__fph.S.sel='a1'")
        await pg.click('#btnSettings'); await pg.wait_for_timeout(150)
        btn=pg.locator('#sheet [data-act=reintake]')
        if await btn.count():
            await btn.first.click(); await pg.wait_for_timeout(200)
            found=False
            for _ in range(12):
                if await pg.locator('#sheet input[data-iop]').count(): found=True; break
                nxt=pg.locator('#stepForm button[type=submit]')
                if not await nxt.count(): break
                await nxt.click(); await pg.wait_for_timeout(120)
            check('setup credit step shows month-opened inputs', found)
            if found:
                await pg.fill('#sheet input[data-iop="vx"]', mon(3))
                for _ in range(6):
                    nxt=pg.locator('#stepForm button[type=submit]')
                    if not await nxt.count(): break
                    await nxt.click(); await pg.wait_for_timeout(150)
                v=await pg.evaluate("window.__fph.S.people.a1.cards.find(c=>c.id==='vx').opened")
                check('setup saves month opened', v==mon(3))
        else:
            check('setup credit step shows month-opened inputs', False)

        # ---- Privacy: family card carries none of the new private fields
        fc=await pg.evaluate("window.__fph.familyCard(window.__fph.norm(window.__fph.S.people.a1))")
        check('family card has no credits-used / own values / open dates', all(x not in fc for x in ['cuHide','myCpp','"cu"','opened']))

        # ---- Bad saved data is cleaned
        await pg.evaluate("""(()=>{const p=window.__fph.S.people.a1;p.cu={'x':'1','amxg.uber':{a:1},'amxp.resy':'2026-Q4'};p.myCpp={UR:99,ZZ:1,MR:1.5};p.cards[0].opened='2026-13';window.__fph.saveLocal()})()""")
        await pg.reload(); await pg.wait_for_timeout(500)
        q=await pg.evaluate("(()=>{const p=window.__fph.S.people.a1;return{cu:p.cu,my:p.myCpp,op:p.cards[0].opened}})()")
        check('bad saved values cleaned on load', q['cu']=={'amxp.resy':'2026-Q4'} and q['my']=={'MR':1.5} and q['op'] is None)

        # ---- layout
        ow=await pg.evaluate("(window.__fph.S.tab='wallet',window.__fph.render(),document.documentElement.scrollWidth<=window.innerWidth+1)")
        check('no horizontal overflow on Wallet at 390px', ow)
        small=await pg.evaluate("[...document.querySelectorAll('[data-cred],[data-credhide]')].filter(b=>b.getBoundingClientRect().height<44).length")
        check('credit buttons are 44px tall', small==0)
        check('no page errors', not errs)
        await b.close()
    fails=[k for k,v in R.items() if not v]
    print('FAILS:',fails,'ERRORS:',errs)
    print('\nstress28 (credits, 5/24, award help, trend, own values, confirmations, stale) '+('PASSED' if not fails and not errs else 'FAILED'))
asyncio.run(main())
