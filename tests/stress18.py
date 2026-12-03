import asyncio, json
from playwright.async_api import async_playwright
PORT=8766; URL=f'http://localhost:{PORT}/index.html?test=1'
R={}
def check(k,v): R[k]=bool(v); print(('PASS ' if v else 'FAIL ')+k)
async def E(pg,expr): return await pg.evaluate('(async()=>{with(window.__fph){return ('+expr+')}})()')
FEED={'updated':'2099-01-01','deals':[],'news':[],
 'cards':[{'id':'newx','n':'Test Bank Rewards Card','bank':'Test Bank','cur':'UR','fee':0,'r':{'dining':4,'hack':99},'perks':[['Free coffee',50]]},
          {'id':'csp','n':'Chase Sapphire Preferred','bank':'Chase','cur':'UR','fee':95,'r':{'dining':3,'gas':3,'travel':2,'bills':3},'note':'updated by feed'},
          {'id':'<bad>','n':'x','cur':'UR'},{'id':'zz','n':'Bad currency','cur':'__proto__'}],
 'tips':[{'t':'Feed tip for Sapphire holders.','card':'csp'},{'t':'Feed tip for everyone.'},{'t':'Expired tip','until':'2020-01-01'},{'t':'<b>x</b>'*100}]}
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844}); await ctx.add_init_script("try{localStorage.setItem('fph.tour','1');localStorage.setItem('fph.seen','9999')}catch(e){}")
        await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin=f'http://localhost:{PORT}')
        await ctx.route('**/feed.json',lambda r:r.fulfill(status=200,content_type='application/json',body=json.dumps(FEED)))
        pg=await ctx.new_page(); pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        await pg.goto(URL); await pg.evaluate("""()=>localStorage.setItem('fph.v2',JSON.stringify({schema:3,people:{own1:{id:'own1',local:true,name:'Miguel',level:'full',cards:[{id:'csp'}],bal:[{p:'UR',amt:1000}],trips:[{dest:'Kyoto, Japan',start:'2027-04-01',plan:'Day 1: temples'}],created:1700000000000}}}))"""); await pg.reload(); await pg.wait_for_timeout(400)
        check('feed adds a new card', await E(pg,"!!card('newx')&&card('newx').r.dining===4&&!('hack' in card('newx').r)"))
        check('feed updates an existing card', await E(pg,"card('csp').note==='updated by feed'"))
        check('bad feed cards dropped', await E(pg,"!card('<bad>')&&!card('zz')"))
        check('feed tips used, expired and oversized dropped', await E(pg,"(()=>{const t=tipsFor(norm(S.people.own1));return t.includes('Feed tip for Sapphire holders.')&&t.includes('Feed tip for everyone.')&&!t.includes('Expired tip')&&!t.some(x=>x.includes('<b>'))})()"))
        await pg.click('#view [data-act=intake]') if False else None
        # feedback
        await pg.evaluate("navigator.share=undefined"); await E(pg,"(S.tab='today',render())")
        await pg.evaluate("()=>{const b=document.createElement('button');b.dataset.act='feedback';b.id='fb';document.body.appendChild(b)}"); await pg.click('#fb')
        await pg.click('[data-fbk="A card or rule is out of date"]'); await pg.fill('#fbTxt','My Delta card is missing'); await pg.click('[data-act=sendfb]'); await pg.wait_for_timeout(150)
        clip=await pg.evaluate('navigator.clipboard.readText()')
        check('feedback includes message, version and screen', 'My Delta card is missing' in clip and 'out of date' in clip and 'Version' in clip)
        check('feedback never includes balances or cards', '1000' not in clip and 'Sapphire' not in clip and 'csp' not in clip)
        await pg.click('#sheet [data-close]')
        # trip links
        await pg.click('[data-t=trips]'); h=await pg.inner_html('#view')
        check('trip has Map link', 'google.com/maps/search' in h and 'Kyoto' in h)
        await pg.click('[data-viewplan="0"]'); h=await pg.inner_html('#sheetIn')
        check('plan sheet links to Maps, Flights, Hotels and Share', all(x in h for x in ['google.com/maps','travel/flights','travel/hotels','data-shareplan']))
        await pg.click('[data-shareplan="0"]'); await pg.wait_for_timeout(150)
        check('share plan copies text', 'Day 1: temples' in await pg.evaluate('navigator.clipboard.readText()'))
        # settings has feedback entry
        await b.close()
    print('FAILS:',[k for k,v in R.items() if not v]); print('ERRORS:',json.dumps(errs[:8],indent=1))
asyncio.run(main())
