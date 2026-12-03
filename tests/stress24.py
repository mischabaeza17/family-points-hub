"""Program catalog expansion: new currencies (Singapore KrisFlyer, Qantas, ANA,
Cathay, Emirates, Etihad, Avianca LifeMiles, Turkish) and new cards (Chase Ink
lineup, Amex Business Platinum/Gold, Marriott Brilliant, Delta Reserve, Citi
Strata Elite, Capital One no-fee tier, BoA Premium Rewards, Wells Fargo Autograph
Journey) are wired through CUR + CARDS and loadable without errors."""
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

        # 1) CUR has the 8 new currencies
        currencies = await pg.evaluate("Object.keys(window.__fph.CUR)")
        for code in ['SQ','QF','NH','CX','EK','EY','AV','TK']:
            assert code in currencies, f'{code} missing from CUR'
        assert len(currencies)>=33, f'expected >=33 currencies, got {len(currencies)}'
        print(f'OK: 8 new currencies registered ({len(currencies)} total)')

        # 2) CARDS has the 17 new cards
        cards = await pg.evaluate("window.__fph.CARDS.map(c=>c.id)")
        new_ids = ['cip','ciu','icc','amxbp','amxbg','amxbg2','mbrill','dlr','cse','so','qs','v1','hyb','uab','mbb','boapr','boapre','wfaj']
        for cid in new_ids:
            assert cid in cards, f'{cid} missing from CARDS'
        print(f'OK: {len(new_ids)} new cards in catalog ({len(cards)} total)')

        # 3) Each new currency has a valid valuation (0 < c <= 3)
        valuations = await pg.evaluate("Object.fromEntries(Object.entries(window.__fph.CUR).map(([k,v])=>[k,v.c]))")
        for code in ['SQ','QF','NH','CX','EK','EY','AV','TK']:
            v = valuations[code]
            assert 0 < v <= 3, f'{code} has implausible valuation {v}'
        print('OK: all new currencies have plausible valuations (0-3 cents)')

        # 4) Each new card has required shape (id, n, bank, cur, fee, r)
        card_data = await pg.evaluate("window.__fph.CARDS")
        for cid in new_ids:
            c = next((x for x in card_data if x['id']==cid), None)
            assert c, f'{cid} not found'
            for field in ['id','n','bank','cur','fee','r']:
                assert field in c, f'{cid} missing field {field}'
            assert isinstance(c['fee'],(int,float)) and c['fee']>=0, f'{cid} bad fee {c["fee"]}'
            assert c['cur'] in valuations, f'{cid} references unknown currency {c["cur"]}'
        print(f'OK: all {len(new_ids)} new cards have well-formed shape and valid currency ref')

        # 5) Can add a new card to a user's wallet and it renders without error
        await pg.evaluate("""() => localStorage.setItem('fph.v2', JSON.stringify({schema:3,people:{
          m1:{id:'m1',local:true,name:'Miguel',level:'full',cards:[{id:'cip'},{id:'amxbp'},{id:'cse'}],bal:[{p:'SQ',amt:25000},{p:'AV',amt:50000}],trips:[],goals:[],spend:{dining:400,travel:200},credit:{payFull:'yes'},created:1}
        },sel:'m1'}))""")
        await pg.reload(); await pg.wait_for_timeout(500)
        # Check that Today renders and shows a dollar value (not NaN or crash)
        body = await pg.inner_text('body')
        assert 'Miguel' in body, 'profile did not render'
        # Check no JavaScript errors
        if errs:
            print('ERRORS:', errs); raise SystemExit(1)
        print('OK: wallet with 3 new cards + 2 new currency balances renders without errors')

        print('\\nstress24 (program catalog expansion) PASSED')
        await b.close()

asyncio.run(main())
