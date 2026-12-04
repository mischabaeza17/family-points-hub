"""Game mode removed: no XP/badges/leaderboard/quests anywhere, old saved profiles
with game ON load cleanly and are switched off, family cards no longer carry game
data, incoming old family cards with game data still import. Plus: points
expiring in under 14 days now produce a due-today reminder (previously dropped)."""
import asyncio, json, base64, datetime
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'
def plus(d): return (datetime.date.today()+datetime.timedelta(days=d)).isoformat()
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)

async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844})
        await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(300)
        # Old saved data: two people with game ON, XP, badges, streaks; points expiring in 5 days
        await pg.evaluate(f"""()=>localStorage.setItem('fph.v2',JSON.stringify({{schema:3,people:{{
          a1:{{id:'a1',local:true,name:'Ana',level:'full',cards:[{{id:'csp'}}],bal:[{{p:'UR',amt:40000,exp:'{plus(5)}'}}],certs:[{{n:'Hyatt free night',exp:'{plus(9)}'}}],game:{{on:true,set:true,xp:640,badges:['setup','import'],streak:3,lastWk:1}},ideas:[{{dest:'Maui'}}],created:1}},
          b1:{{id:'b1',shared:true,name:'Ben',cards:[{{id:'cdc'}}],bal:[],game:{{on:true,xp:200,badges:[],streak:2}},ideas:[{{dest:'Maui'}}],created:2}}
        }},sel:'a1'}}))""")
        await pg.reload(); await pg.wait_for_timeout(600)

        t=await pg.inner_text('#view')
        check('old game data loads without errors', not errs)
        check('no XP / level card on Today', 'XP' not in t and 'Globetrotter' not in t and 'Navigator' not in t)
        check('game switched off for old profile', not (await pg.evaluate("window.__fph.norm(window.__fph.S.people.a1).game.on")))

        # Health tab: no badges grid
        await pg.click('[data-t=health]'); t=await pg.inner_text('#view')
        check('no Badges grid on Health', 'Badges' not in t)

        # Family view: no leaderboard/quests, idea board still there
        await pg.evaluate("(window.__fph.S.sel='fam',window.__fph.S.tab='today',window.__fph.render())"); t=await pg.inner_text('#view')
        check('no leaderboard or quests in Family', 'leaderboard' not in t.lower() and 'Family quests' not in t and 'Family fun' not in t)
        check('idea board still in Family', 'Idea board' in t)

        # Settings: no Game mode toggle
        await pg.evaluate("(window.__fph.S.sel='a1',window.__fph.render())")
        await pg.click('#btnSettings'); await pg.wait_for_timeout(150)
        t=await pg.inner_text('#sheet')
        check('no Game mode toggle in Settings', 'Game mode' not in t and 'game level' not in t.lower())
        await pg.click('#sheet [data-close]'); await pg.wait_for_timeout(100)

        # Outgoing family card carries no game data
        fc=await pg.evaluate("window.__fph.familyCard(window.__fph.norm(window.__fph.S.people.a1))")
        check('family card has no game field', 'game' not in fc)

        # Incoming OLD family card with game array still imports
        old={'v':1,'id':'oldc1','name':'Cleo','cards':['csp'],'game':[900,5,4]}
        link=URL+'#join='+base64.urlsafe_b64encode(json.dumps(old).encode()).decode().rstrip('=')
        await pg.goto(link); await pg.wait_for_timeout(500)
        ok=await pg.evaluate("!!window.__fph.S.people.oldc1 && !window.__fph.S.people.oldc1.game.on")
        check('old family card with game data imports, game off', ok)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')

        # Bug fix: points expiring in 5 days + certificate in 9 days -> due-today reminders + Today badge
        await pg.evaluate("(window.__fph.S.sel='a1',window.__fph.S.tab='today',window.__fph.render())"); t=await pg.inner_text('#view')
        check('points expiring in 5 days shown in Coming up', 'points expire in 5 days' in t)
        check('certificate expiring in 9 days shown', 'Hyatt free night expires in 9 days' in t)
        check('Today tab shows urgent badge', await pg.evaluate("!!document.querySelector('nav.tabs [data-t=today] .badge')"))

        # Check-in no longer awards XP
        await pg.click('#view [data-act=checkin]'); await pg.click('[data-act=checkdone]'); await pg.wait_for_timeout(200)
        g=await pg.evaluate("JSON.parse(localStorage.getItem('fph.v2')).people.a1.game")
        check('check-in awards nothing', not g.get('on') and not g.get('xp'))

        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1")
        check('no horizontal overflow', not ow)
        bad=[k for k,v in R.items() if not v]
        print('FAILS:',bad,'ERRORS:',errs)
        await b.close()
        if bad or errs: raise SystemExit(1)
        print('\nstress27 (game mode removed + near-expiry fix) PASSED')

asyncio.run(main())
