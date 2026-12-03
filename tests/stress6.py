async def _ctx(c,t):
    await c.add_init_script(t); return c
import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8765/index.html'
async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        pg=await ((await _ctx(await b.new_context(viewport={'width':390,'height':844},device_scale_factor=2),TOUR))).new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e))); pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL)
        # quick setup: name typed then toggle keeps name
        (await pg.click('.chip.add') if await pg.locator('.chip.add').count() and await pg.locator('#view [data-act=intake]').count()==0 else await pg.click('#view [data-act=intake]')); (await pg.click('#sheet [data-act=intake]') if await pg.locator('#sheet [data-act=intake]').count() else None); await pg.fill('#i-name','Nora'); await pg.click('.opt[data-o=quick][data-v="0"]'); await pg.click('.opt[data-o=quick][data-v="1"]')
        print('name kept after toggle:', await pg.input_value('#i-name')=='Nora')
        steps=0
        while await pg.locator('#stepForm').count() and steps<10:
            steps+=1; await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(80)
        print('quick steps:', steps)
        if await pg.locator('#sheet.on').count(): await pg.click('#sheet [data-close]')
        t=await pg.inner_text('#view'); print('finish-setup rec:', 'Finish setup' in t, '| not-cash label:', 'not cash' in t)
        # calculator
        await pg.click('[data-t=trips]'); await pg.fill('#rc-c','700'); await pg.fill('#rc-p','25000'); await pg.fill('#rc-t','11'); await pg.select_option('#rc-k','UA')
        print('calc great:', (await pg.inner_text('#rcOut'))[:60])
        await pg.fill('#rc-c','150'); print('calc cash:', (await pg.inner_text('#rcOut'))[:40])
        # family data: Nora local + Miguel shared (UA 42k + UR 90k) + Rosa shared (UA 18k), ideas overlap, game streaks
        await pg.evaluate("""()=>{const s=JSON.parse(localStorage.getItem('fph.v2'));const id=Object.keys(s.people)[0];s.people[id].bal=[{p:'UA',amt:10000}];s.people[id].ideas=[{dest:'Maui',why:'beach'}];s.people[id].game={on:true,xp:120,badges:['setup'],streak:1,set:true};
          s.people.mig1={id:'mig1',shared:true,name:'Miguel',cards:[{id:'csp'}],bal:[{p:'UA',amt:42000},{p:'UR',amt:90000}],ideas:[{dest:'Maui'}],game:{on:true,xp:300,badges:[],streak:2},saved:850,sharedAt:Date.now(),created:2};
          s.people.ros1={id:'ros1',shared:true,name:'Rosa',cards:[{id:'cdc'}],bal:[{p:'UA',amt:18000}],ideas:[{dest:'Maui'}],game:{on:true,xp:90,badges:[],streak:1},saved:0,sharedAt:Date.now(),created:3};localStorage.setItem('fph.v2',JSON.stringify(s))}""")
        await pg.reload(); await pg.click('.chip[data-sel=fam]'); await pg.click('[data-t=today]'); await pg.wait_for_timeout(200)
        t=await pg.inner_text('#view')
        print('better together:', 'Better together' in t, [l for l in t.split('\n') if 'unlock' in l][:1])
        print('quests:', [l for l in t.split('\n') if '/6 done' in l][:1], '| dream team done:', '✓ Dream team' in t, '| streak squad:', '✓ Streak squad' in t)
        print('saved stub:', '$850' in t)
        await pg.screenshot(path='/home/claude/tests/60_family_together.png',full_page=True)
        await pg.click('.chip[data-sel=mig1]'); t=await pg.inner_text('#view'); print('shared view ok:', 'family card' in t)
        await pg.click('[data-t=learn]') if await pg.locator('[data-t=learn]').count() else None
        nora=await pg.evaluate("Object.keys(JSON.parse(localStorage.getItem('fph.v2')).people)[0]")
        await pg.click(f'.chip[data-sel="{nora}"]'); await pg.click('[data-t=today]'); (await pg.click('#view [data-level=full]') if await pg.locator('#view [data-level=full]').count() else None); await pg.click('[data-t=learn]'); t=await pg.inner_text('#view'); print('glossary:', 'What does that mean?' in t)
        await pg.click('[data-t=trips]'); t=await pg.inner_text('#view'); print('top up line:', 'Top up from' in t or 'Moves to' in t)
        # finish setup flow -> full
        await pg.click('[data-t=today]'); await pg.click('[data-act=reintake]'); n=0
        while await pg.locator('#stepForm').count() and n<12:
            n+=1; await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(60)
        print('full steps on finish:', n); t=await pg.inner_text('#view'); print('finish rec gone:', 'Finish setup' not in t)
        ow=await pg.evaluate("document.documentElement.scrollWidth>window.innerWidth+1"); print('overflow:', ow)
        await b.close()
    print('ERRORS:',json.dumps(errs,indent=1))
asyncio.run(main())
