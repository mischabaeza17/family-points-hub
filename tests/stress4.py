async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json, base64
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
IOS='Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1'
async def intake(pg,name,house,mode,kids,pet,access,game,payer='me',payfull='yes',cards=(),spend=None):
    (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None)
    await pg.click('.opt[data-o=quick][data-v="0"]'); await pg.fill('#i-name',name); await pg.click(f'.opt[data-v={house}]'); await pg.click('#stepForm button[type=submit]')
    for k,v in kids.items(): await pg.fill(f'#kd-{k}',str(v))
    await pg.click(f'.opt[data-o=pet][data-v={pet}]'); await pg.click(f'.opt[data-o=access][data-v={access}]'); await pg.click('#stepForm button[type=submit]')
    await pg.click(f'.opt[data-o=mode][data-v={mode}]'); assert await pg.locator('.opt[data-o=gameon]').count()==0, 'game question should be gone'; await pg.click('#stepForm button[type=submit]')
    await pg.fill('#i-home','AUS'); await pg.click('.opt[data-o="work.style"][data-v=hybrid]'); await pg.click('#stepForm button[type=submit]')
    await pg.click('.opt[data-o=hot][data-v=IHG]'); await pg.click('#stepForm button[type=submit]')
    pre=await pg.inner_text('#stepForm'); await pg.click('#stepForm button[type=submit]')
    for c in cards: await pg.click(f'.opt[data-o=cards][data-v={c}]')
    await pg.click('#stepForm button[type=submit]')
    for k,v in (spend or {}).items(): await pg.fill(f'#s-{k}',str(v))
    await pg.click('#stepForm button[type=submit]')
    await pg.click(f'.opt[data-o="credit.payer"][data-v={payer}]')
    if payfull: await pg.click(f'.opt[data-o="credit.payFull"][data-v={payfull}]')
    await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(250)
    return pre
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=(await _ctx(await b.new_context(viewport={'width':390,'height':844},user_agent=IOS,device_scale_factor=2),TOUR))
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        # Sister: 3 toddlers
        pre=await intake(pg,'Lucia','family','auto',{'u2':1,'k25':2},'none','none','0',cards=['csp'],spend={'grocery':900,'dining':300})
        print('toddler preselect shown:', 'pre-picked' in pre)
        await pg.click('#sheet [data-close]') if await pg.locator('#sheet.on').count() else None
        await pg.click('[data-t=today]'); t=await pg.inner_text('#view')
        print('party line:', 'Traveling with 3 kids (3 under 6)' in t, '| kids seats rec:', 'sit with you' in t)
        await pg.click('[data-t=trips]'); t=await pg.inner_text('#view'); print('checklist kids:', 'With kids' in t)
        # Miguel with large dog
        await intake(pg,'Miguel','couple','coach',{},'dogL','none','0',cards=['csp','amxg'])
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        await pg.click('[data-t=today]'); t=await pg.inner_text('#view'); print('dog recs:', 'Pet-friendly' in t or 'Large dog' in t)
        await pg.click('[data-t=trips]'); t=await pg.inner_text('#view'); print('checklist pet:', 'With your pet' in t)
        # Mom: retired, partner pays, slower pace (game mode removed Dec 2026)
        await intake(pg,'Mom','retired','auto',{},'none','pace','1',payer='partner',payfull=None,cards=['cdc'])
        g0=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('fph.v2')).people).find(p=>p.name==='Mom').game"); assert not g0.get('on'), 'game must be off'; print('game off after setup:', not g0.get('on'))
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        await pg.click('[data-t=today]'); t=await pg.inner_text('#view'); assert 'XP' not in t, 'no XP card'; print('no game card:', 'XP' not in t, '| AU rec:', "partner" in t.lower())
        await pg.click('[data-t=trips]'); await pg.click('[data-act=surprise]'); s=await pg.inner_text('#surpriseOut'); print('surprise picks:', s.split('\n')[0:1])
        await pg.locator('#surpriseOut [data-metoo]').first.click(); await pg.wait_for_timeout(200)
        await pg.click('[data-act=idea]'); await pg.fill('#id-d','Banff'); await pg.fill('#id-w','lakes'); await pg.click('#ideaForm button[type=submit]')
        t=await pg.inner_text('#view'); print('idea board has Banff:', 'Banff' in t)
        await pg.click('[data-t=today]'); (await pg.click('#view [data-level=full]') if await pg.locator('#view [data-level=full]').count() else None); await pg.click('[data-act=checkin]'); await pg.click('[data-act=checkdone]'); await pg.wait_for_timeout(200)
        g=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('fph.v2')).people).find(p=>p.name==='Mom').game"); assert not g.get('on') and not g.get('xp'), 'check-in must not award XP'; print('check-in, no XP:', g.get('xp'))
        await pg.click('[data-t=health]'); t=await pg.inner_text('#view'); assert 'Badges' not in t, 'badges grid gone'; print('no badges grid:', 'Badges' not in t, '| credit 14 for partner payer:', 'Credit-safe habits\n14/20' in t or '14/20' in t)
        # reminders dedupe
        await pg.click('[data-t=today]'); await pg.click('#view [data-act=remind]'); n1=await pg.locator('#sheet a[data-addone]').count()
        await pg.locator('#sheet a[data-addall]').click(); await pg.wait_for_timeout(200); await pg.click('#sheet [data-close]')
        await pg.click('#view [data-act=remind]'); n2=await pg.locator('#sheet a[data-addone]').count(); print('reminders before/after add-all:', n1, n2); await pg.click('#sheet [data-close]')
        # reshare nudge
        await pg.click('#view [data-share]'); await pg.click('#sheet [data-close]')
        await pg.click('[data-t=trips]'); await pg.click('[data-act=idea]'); await pg.fill('#id-d','Lisbon'); await pg.click('#ideaForm button[type=submit]')
        await pg.click('[data-t=today]'); t=await pg.inner_text('#view'); print('reshare nudge:', 'changed' in t)
        # family view: idea board stays; leaderboard/quests removed
        await pg.click('[data-sel=fam]'); t=await pg.inner_text('#view'); assert 'leaderboard' not in t.lower() and 'Family quests' not in t; print('family idea board:', 'Idea board' in t, '| no leaderboard/quests: True')
        await pg.screenshot(path='/home/claude/tests/40_family.png',full_page=True)
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:', ow)
        # whats new on version bump
        await pg.evaluate("localStorage.setItem('fph.ver','old')"); await pg.reload(); await pg.wait_for_timeout(300); print('whats new shown:', "What's new" in await pg.inner_text('#sheetIn'))
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
