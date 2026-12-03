"""Round 6 fixes: Amex Business Platinum fee corrected, WF Autograph Journey
earning rate corrected, Quick Add card aliases and referral phrasings expanded."""
import asyncio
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
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(300)

        # seed two people so referrer parsing has candidates
        await pg.evaluate("""() => localStorage.setItem('fph.v2', JSON.stringify({schema:3,people:{
          m1:{id:'m1',local:true,name:'Miguel',level:'full',cards:[{id:'cfu'}],bal:[{p:'UR',amt:10000}],bonus:[],trips:[],spend:{dining:400},credit:{payFull:'yes'},created:1},
          s1:{id:'s1',name:'Shelly',shared:true,cards:[{id:'csp'}],bal:[],bonus:[],trips:[],created:2}
        },sel:'m1'}))""")
        await pg.reload(); await pg.wait_for_timeout(500)

        # 1) Amex Business Platinum fee corrected to $895
        fee = await pg.evaluate("window.__fph.CARDS.find(c=>c.id==='amxbp').fee")
        assert fee==895, f'Amex Business Platinum fee should be 895, got {fee}'
        print('OK: Amex Business Platinum fee is $895')

        # 2) WF Autograph Journey travel rate corrected to 4
        travel = await pg.evaluate("window.__fph.CARDS.find(c=>c.id==='wfaj').r.travel")
        assert travel==4, f'WF Autograph Journey travel rate should be 4 (airlines), got {travel}'
        print('OK: WF Autograph Journey travel rate is 4 (airlines)')

        # 3) Quick Add recognizes acronyms + short names
        for sentence, expected in [
            ('Signed up for CSP, 75k bonus after $5000', 'csp'),
            ('Got the Chase Sapphire, 100k signup bonus for $6k spend', 'csp'),
            ('Approved for CSR, 125k Chase Sapphire Reserve bonus', 'csr'),
            ('Got biz platinum, 150k welcome for 20k spend', 'amxbp'),
            ('Opened autograph journey, $95 fee, 60k bonus', 'wfaj'),
        ]:
            parsed = await pg.evaluate(f"window.__fph.quickParse({sentence!r}, window.__fph.people())")
            assert len(parsed['signups'])>=1, f'no signup for {sentence!r}: {parsed}'
            assert parsed['signups'][0]['cardId']==expected, f'wrong card for {sentence!r}: got {parsed["signups"][0]["cardId"]}, expected {expected}'
        print('OK: Quick Add handles CSP/CSR/Chase Sapphire/biz platinum/autograph journey')

        # 4) Quick Add recognizes alternative referral phrasings
        for sentence in [
            'Just signed up for Chase Sapphire Preferred, Shelly referred me, 75k for $5k',
            "Opened CSP using Shelly's link, 75k bonus after $5000 spend",
            'Got CSP with referral from Shelly, 75k points',
        ]:
            parsed = await pg.evaluate(f"window.__fph.quickParse({sentence!r}, window.__fph.people())")
            assert len(parsed['signups'])>=1, f'no signup: {sentence!r}'
            assert parsed['signups'][0]['referrer']=='Shelly', f'referrer not found in: {sentence!r}: got {parsed["signups"][0]["referrer"]!r}'
        print("OK: Quick Add handles 'X referred me', 'X link', and 'referral from X'")

        if errs: print('ERRORS:', errs); raise SystemExit(1)
        print('\\nstress25 (round 6 fixes) PASSED')
        await b.close()

asyncio.run(main())
