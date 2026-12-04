"""Metrics audit: the same number must read the same everywhere, and follow-on numbers must update
by themselves (no extra typing). Covers total value, Chase 5/24, credits, fee check, value bar,
bonus progress, applications → cards → 5/24, and Quick add side effects."""
import asyncio, datetime, re
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html?test=1'
T=datetime.date.today()
def mon(k):
    y,m=T.year,T.month-k
    while m<=0: m+=12; y-=1
    return f'{y}-{m:02d}'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
def dollars(t): return [int(x.replace(',','')) for x in re.findall(r'\$([\d,]+)',t)]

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
        cards=[{'id':'amxg','opened':mon(20),'feeMonth':5},{'id':'csr','opened':mon(14),'feeMonth':2},{'id':'cfu','opened':mon(10)},{'id':'bcp','opened':mon(3)}]
        await pg.evaluate("""(c)=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{
          a1:{id:'a1',local:true,name:'Ana',level:'full',cards:c.cards,credit:{opened24:0,payFull:'yes'},spend:{dining:800,grocery:600,gas:200,travel:300,bills:400,other:500},
              bal:[{p:'UR',amt:90000},{p:'MR',amt:40000},{p:'AA',amt:25000}],bonus:[{card:'bcp',spend:3000,spent:1200,by:c.by,pts:250,done:false}],created:Date.now()}},sel:'a1'}))""",{'cards':cards,'by':(T+datetime.timedelta(days=20)).isoformat()})
        await pg.reload(); await pg.wait_for_timeout(500)
        F="window.__fph"; NP=f"{F}.norm({F}.S.people.a1)"

        # 1. Total value: Today == balValue == weekly snapshot
        bv=await pg.evaluate(f"Math.round({F}.balValue({NP}))")
        big=dollars(await pg.inner_text('.ticket .big'))
        h=await pg.evaluate(f"{F}.S.people.a1.hist.slice(-1)[0]")
        check('total value: Today number == calculation == saved snapshot', big and big[0]==bv and h.get('v')==bv)

        # 2. 5/24 everywhere
        n=await pg.evaluate(f"{F}.n524({NP}).n")
        await pg.click('[data-t=wallet]'); await pg.wait_for_timeout(200)
        wt=await pg.inner_text('#view')
        m=re.search(r'Chase 5/24: (\d)/5',wt)
        await pg.click('[data-t=health]'); await pg.wait_for_timeout(200)
        ht=await pg.inner_text('#view'); m2=re.search(r'New cards in 24 months\s*(\d)/5',ht)
        check('5/24: Wallet == Health == calculation', m and m2 and int(m.group(1))==int(m2.group(1))==n==4)

        # 3. Applications → card → 5/24 (+1) → Chase suggestions stop, with zero extra typing
        await pg.evaluate(f"(()=>{{const p={F}.S.people.a1;p.apps=[{{id:'q1',card:'csp',d:'{T.isoformat()}',st:'pending',steps:{{}}}}];{F}.saveLocal();{F}.S.tab='wallet';{F}.render()}})()")
        await pg.wait_for_timeout(200)
        await pg.click('[data-appst="q1:approved"]'); await pg.wait_for_timeout(250)
        n2=await pg.evaluate(f"{F}.n524({NP}).n")
        chase=await pg.evaluate(f"{F}.nextCards({NP}).some(x=>x.c.bank==='Chase')")
        wt=await pg.inner_text('#view')
        check('approving an application adds the card and bumps 5/24 by 1', n2==n+1 and 'Chase 5/24: 5/5' in wt)
        check('at 5/24 Chase cards drop out of suggestions automatically', not chase)
        hc=await pg.evaluate(f"{F}.credList({NP}).some(x=>x.c.id==='csp')")
        check('new card with no credit list adds no phantom credits', not hc)

        # 4. Credits: header numbers == sum of rows; setup screen uses the same yearly figure
        L=await pg.evaluate(f"{F}.credList({NP}).filter(x=>!x.hidden)")
        left=round(sum(x['amt'] for x in L if not x['used']))
        yr=round(sum(x['amt']*{'m':12,'q':4,'h':2,'y':1,'cm':1}[x['cad']] for x in L))
        ct=await pg.inner_text('#sec-credits')
        hl=dollars(ct.split('\n')[1] if '\n' in ct else ct)
        check('credits: "left this period" == sum of unused rows', ('$'+f'{left:,}') in ct)
        check('credits: "$X/yr" == sum of yearly amounts', ('$'+f'{yr:,}/yr') in ct)

        # 5. Fee check == earn + perks + credits, credits part == visible credits x 0.5, and hiding a credit flows through
        fc=await pg.evaluate(f"{F}.feeCheck({NP}).map(x=>({{id:x.c.id,val:x.val,add:x.add,base:x.base,cred:x.cred,fee:x.c.fee}}))")
        g=[x for x in fc if x['id']=='amxg'][0]
        gyr=await pg.evaluate(f"{F}.credList({NP}).filter(x=>x.c.id==='amxg'&&!x.hidden).reduce((t,x)=>t+x.amt*({{m:12,q:4,h:2,y:1,cm:1}})[x.cad],0)")
        check('fee check adds up (earn + perks + credits)', all(x['val']==x['add']+x['base']+x['cred'] for x in fc))
        check('fee check credits == Card credits list at half value', g['cred']==round(gyr*0.5))
        cell=await pg.evaluate("[...document.querySelectorAll('#view td.n small')].map(e=>e.textContent)")
        check('Wallet shows the same fee-check total', any((('$'+f"{g['val']:,}")+' vs $'+str(g['fee'])) in c for c in cell))
        await pg.click('[data-credhide="amxg.dunk"]'); await pg.wait_for_timeout(200)
        g2=[x for x in await pg.evaluate(f"{F}.feeCheck({NP}).map(x=>({{id:x.c.id,cred:x.cred}}))") if x['id']=='amxg'][0]
        check('hiding a credit lowers the fee check by exactly its value', g['cred']-g2['cred']==round(7*12*0.5))

        # 6. Value bar perks == sum of the same per-card numbers
        vb=await pg.evaluate(f"{F}.held({NP}).reduce((s,c)=>s+{F}.perkWorth({NP},c),0)")
        pf=await pg.evaluate(f"{F}.feeCheck({NP}).reduce((s,x)=>s+x.base+x.cred,0)+{F}.held({NP}).filter(c=>!c.fee).reduce((s,c)=>s+{F}.perkWorth({NP},c),0)")
        check('value bar perks == fee-check perks + no-fee card perks', abs(vb-pf)<=1)

        # 7. Bonus: tracker progress == timeline "spend $N more"
        tl=await pg.evaluate(f"{F}.timelineItems({NP}).map(e=>e.title)")
        check('bonus: timeline amount == spend − spent', any('Spend $1,800 more on Amex Blue Cash Preferred' in t for t in tl))
        # 8. Quick add signup: card + bonus + checklist, bonus step ticks itself
        await pg.evaluate(f"{F}.quickAddSheet('Approved for Amex Platinum, 175k bonus after 8000 spend')")
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(150)
        await pg.click('[data-act=quicksave]'); await pg.wait_for_timeout(250)
        st=await pg.evaluate(f"(()=>{{const p={NP};const a=p.apps.find(x=>x.card==='amxp');return a&&{F}.appSteps(p,a).find(s=>s.k==='bonus').on}})()")
        crp=await pg.evaluate(f"{F}.credList({NP}).filter(x=>x.c.id==='amxp').length")
        n3=await pg.evaluate(f"{F}.n524({NP}).n")
        check('one sentence → card, bonus, checklist (bonus step auto-ticked)', st)
        check('…its credits appear immediately', crp>=8)
        check('…and 5/24 updates (6/5)', n3==6)
        check('no page errors', not errs)
        await b.close()
    fails=[k for k,v in R.items() if not v]
    print('FAILS:',fails,'ERRORS:',errs)
    print(f'\nstress30 (metrics audit) {len(R)-len(fails)}/{len(R)} '+('PASSED' if not fails and not errs else 'FAILED'))
asyncio.run(main())
