"""Quick add from text: parse a plain-English sentence into updates (card
signup + welcome bonus + referrer + balance update + trip), confirm the
parse is sensible, save, and verify the data landed in the right places."""
import asyncio, json
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'

async def E(pg,expr): return await pg.evaluate('(()=>{with(window.__fph){return ('+expr+')}})()')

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

        # seed two people: Miguel + Shelly, so referrer matching works
        await pg.evaluate("""() => localStorage.setItem('fph.v2', JSON.stringify({schema:3,people:{
          m1:{id:'m1',local:true,name:'Miguel',level:'full',cards:[{id:'cfu'}],bal:[{p:'UR',amt:10000}],bonus:[],trips:[],spend:{dining:400},credit:{payFull:'yes'},created:1},
          s1:{id:'s1',name:'Shelly',shared:true,cards:[{id:'csp'}],bal:[],bonus:[],trips:[],created:2}
        },sel:'m1'}))""")
        await pg.reload(); await pg.wait_for_timeout(500)

        # 1) Pure unit test on parser
        parsed = await pg.evaluate("""() => window.__fph.quickParse(
          'Signed up for Chase Sapphire Preferred as a referral from Shelly. Spend $5,000 in 3 months for a 75k bonus.',
          window.__fph.people()
        )""")
        print('PARSE RESULT:', json.dumps(parsed, indent=2)[:500])
        assert len(parsed['signups'])==1, f'expected 1 signup, got {parsed}'
        s=parsed['signups'][0]
        assert s['cardId']=='csp', f'wrong card: {s}'
        assert s['spend']==5000, f'wrong spend: {s}'
        assert s['bonus']==75000, f'wrong bonus: {s}'
        assert s['referrer']=='Shelly', f'wrong referrer: {s}'
        assert s['by'] and len(s['by'])==10, f'no deadline: {s}'
        print('OK: Miguel example parsed correctly (CSP, $5k, 75k, referrer=Shelly, deadline set)')

        # 2) Balance-update parse
        parsed2 = await pg.evaluate("""() => window.__fph.quickParse(
          'Just earned 12,500 Chase Ultimate Rewards points',
          window.__fph.people()
        )""")
        assert len(parsed2['balances'])==1, f'expected 1 balance update, got {parsed2}'
        assert parsed2['balances'][0]['cur']=='UR', f'wrong cur: {parsed2}'
        assert parsed2['balances'][0]['amt']==12500, f'wrong amt: {parsed2}'
        print('OK: balance update parsed (UR 12,500)')

        # 3) Trip parse
        parsed3 = await pg.evaluate("""() => window.__fph.quickParse(
          'Booked Kyoto for March 15 2027, 10 nights',
          window.__fph.people()
        )""")
        assert len(parsed3['trips'])==1, f'expected 1 trip, got {parsed3}'
        t=parsed3['trips'][0]
        assert t['dest']=='Kyoto', f'wrong dest: {t}'
        assert t['start']=='2027-03-15', f'wrong date: {t}'
        assert t['nights']==10, f'wrong nights: {t}'
        print('OK: trip parsed (Kyoto, 2027-03-15, 10 nights)')

        # 4) Full end-to-end UI flow: open Quick add, parse, save, verify data
        await pg.click('#view [data-act=quickadd]')
        await pg.wait_for_timeout(200)
        await pg.fill('#qa-t','Signed up for Chase Sapphire Preferred as a referral from Shelly. Spend $5,000 in 3 months for a 75k bonus.')
        await pg.click('[data-act=quickparse]')
        await pg.wait_for_timeout(300)
        # The preview should appear with card, spend, bonus, referrer visible
        sheet_text = await pg.locator('#qaOut').inner_text()
        assert 'Chase Sapphire Preferred' in sheet_text, f'card name missing from preview: {sheet_text[:200]}'
        assert '5000' in sheet_text or '5,000' in sheet_text, f'spend missing: {sheet_text[:300]}'
        print('OK: preview shows parsed fields')

        # Save
        await pg.click('[data-act=quicksave]')
        await pg.wait_for_timeout(400)

        # Verify the data landed in localStorage
        state = await pg.evaluate("JSON.parse(localStorage.getItem('fph.v2')).people.m1")
        card_ids = [c['id'] for c in state['cards']]
        assert 'csp' in card_ids, f'csp not added to cards: {card_ids}'
        assert len(state['bonus'])>=1, f'bonus tracker not added: {state["bonus"]}'
        bonus = state['bonus'][0]
        assert bonus['card']=='csp', f'wrong bonus card: {bonus}'
        assert bonus['spend']==5000, f'wrong bonus spend: {bonus}'
        assert bonus['pts']==75000, f'wrong bonus pts: {bonus}'
        assert bonus.get('ref')=='Shelly', f'referrer not recorded: {bonus}'
        assert not bonus.get('done'), f'bonus should not be done yet'
        print('OK: csp card added, bonus tracker created with spend=$5k pts=75k ref=Shelly')

        # 5) Nonsense input shouldn't crash
        await pg.click('#view [data-act=quickadd]'); await pg.wait_for_timeout(200)
        await pg.fill('#qa-t','hello world nothing to see here')
        await pg.click('[data-act=quickparse]'); await pg.wait_for_timeout(200)
        msg = await pg.locator('#qaOut').inner_text()
        assert "didn't spot" in msg.lower() or 'try naming' in msg.lower(), f'expected friendly nothing-found message, got: {msg[:200]}'
        print('OK: nonsense input shows friendly nothing-found message')

        if errs: print('ERRORS:', errs); raise SystemExit(1)
        print('\\nstress22 (quick add from text) PASSED')
        await b.close()

asyncio.run(main())
