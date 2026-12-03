"""Push notifications: off by default, opt-in only, subscribe payload carries
no personal/financial data, toggle reflects state, works with feed.json's
pushEndpoint/pushPublicKey wiring (cleanFeed/applyFeed)."""
import asyncio, json
from playwright.async_api import async_playwright
PORT=8766
URL=f'http://localhost:{PORT}/index.html?test=1'

async def main():
    errs=[]
    async with async_playwright() as pw:
        TOUR="try{localStorage.setItem('fph.tour','1')}catch(e){}"
        # Real browser push-registration requires reaching Google's/Mozilla's push
        # service over the network, which this sandbox's egress allowlist blocks.
        # The RFC 8291/8292 crypto itself is proven independently in
        # worker/local-test.js (encrypt here, decrypt with the real receiver math,
        # assert round-trip + no personal data). Here we stub only the one native
        # call that needs real network (PushManager.subscribe) so this test can
        # verify OUR code's behavior: permission flow, exactly what gets posted to
        # /subscribe, and that the toggle reflects state correctly.
        STUB_PUSH="""
        window.__fakeSub = null;
        const fakeKey = 'BBhBX6IDr7fzLaMyWTaxPvwOahyoqz9m8KJAH1b4vFcTBWnP-8h2YQ6pIy7qF1VWYk8K4y3dF5u2t9vK1mN3oQc';
        const fakeAuth = 'dGVzdGF1dGhzZWNyZXQ';
        if (window.PushManager) {
            window.PushManager.prototype.subscribe = async function() {
                window.__fakeSub = {
                    endpoint: 'https://fph-push.example.workers.dev/fake-endpoint/abc123',
                    keys: { p256dh: fakeKey, auth: fakeAuth },
                    toJSON() { return { endpoint: this.endpoint, keys: this.keys }; },
                    unsubscribe: async () => { window.__fakeSub = null; return true; }
                };
                return window.__fakeSub;
            };
            window.PushManager.prototype.getSubscription = async function() { return window.__fakeSub; };
        }
        """
        b=await pw.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
        ctx=await b.new_context(viewport={'width':390,'height':844},permissions=['notifications'])
        await ctx.add_init_script(TOUR)
        await ctx.add_init_script(STUB_PUSH)
        pg=await ctx.new_page()
        pg.on('pageerror',lambda e:errs.append('PAGEERR '+str(e)))
        pg.on('console',lambda m:errs.append('CONSOLE '+m.text) if m.type=='error' else None)
        await pg.goto(URL); await pg.wait_for_timeout(500)

        # quick setup
        await pg.click('text=Set up my profile')
        await pg.click('.opt[data-o=quick][data-v="1"]')
        await pg.fill('#i-name','Dana')
        for _ in range(8):
            if await pg.locator('.opt[data-o=house][data-v=couple]').count(): await pg.click('.opt[data-o=house][data-v=couple]')
            if not await pg.locator('#stepForm').count(): break
            await pg.click('#stepForm button[type=submit]'); await pg.wait_for_timeout(100)
        for _ in range(5):
            if await pg.locator('#sheet.on').count():
                await pg.click('#sheet [data-close]'); await pg.wait_for_timeout(250)
            else:
                break

        # 1) With PR #3 merged, feed.json now ships a real push endpoint. Confirm the
        # toggle gating still works by clearing it at runtime and re-rendering settings.
        await pg.evaluate("""() => {
            const f = JSON.parse(JSON.stringify(window.__fph.S.feed));
            f.pushEndpoint = ''; f.pushPublicKey = '';
            window.__fph.S.feed = f;
            window.__fph.render();
        }""")
        await pg.click('#btnSettings'); await pg.wait_for_timeout(150)
        has_toggle = await pg.locator('#sheet button:has-text("Turn on"), #sheet button:has-text("Turn off")').count()
        assert has_toggle==0, 'push toggle must stay hidden until a real worker endpoint is in feed.json'
        print('OK: push toggle hidden when endpoint cleared')
        await pg.click('#sheet [data-close]'); await pg.wait_for_timeout(100)

        # 2) simulate the weekly feed job publishing a real push endpoint+key
        fake_feed = await pg.evaluate("""() => {
            const f = JSON.parse(JSON.stringify(window.__fph.S.feed));
            f.updated = new Date(Date.now()+86400000).toISOString().slice(0,10);
            f.pushEndpoint = 'https://fph-push.example.workers.dev';
            // a disposable keypair generated solely for this test run — never the app's real VAPID key
            f.pushPublicKey = 'BPljanI28nvTLroN17j7qcPpR5wId2qPFPlBC4enNbnN9PlxpX_Y7NzsaZnVcrxaQG0ri_lJz_fNjdW9tcMdfWQ';
            const ok = window.__fph.applyFeed(f);
            window.__fph.render();
            return ok;
        }""")
        assert fake_feed, 'applyFeed should accept a valid pushEndpoint/pushPublicKey'
        print('OK: feed-driven pushEndpoint/pushPublicKey applied')

        # 3) intercept the /subscribe call to inspect exactly what leaves the phone
        captured = {}
        async def handle_route(route):
            req = route.request
            if req.url.endswith('/subscribe'):
                captured['subscribe_body'] = req.post_data
            await route.fulfill(status=200, body='{"ok":true}', headers={'content-type':'application/json'})
        await pg.route('https://fph-push.example.workers.dev/**', handle_route)

        await pg.click('#btnSettings'); await pg.wait_for_timeout(150)
        assert await pg.locator('#sheet button:has-text("Turn on")').count()>=1, 'push toggle should appear once feed supplies an endpoint'
        await pg.click('#sheet button:has-text("Turn on")')
        await pg.wait_for_timeout(1000)

        assert 'subscribe_body' in captured, 'enabling push should POST to /subscribe'
        body = json.loads(captured['subscribe_body'])
        assert set(body.keys()) <= {'endpoint','keys','expirationTime'}, f'subscribe payload has unexpected fields: {body.keys()}'
        blob = json.dumps(body)
        for bad in ['Dana','card','amex','chase','balance','$']:
            assert bad.lower() not in blob.lower(), f'subscribe payload leaked "{bad}": {blob}'
        print('OK: /subscribe payload is endpoint+keys only, no name/card/balance data')

        await pg.wait_for_timeout(200)
        on_text = await pg.locator('#sheet').inner_text()
        assert 'Turn off' in on_text, 'Settings should reflect push is now on'
        print('OK: Settings shows Turn off after enabling')

        # 4) disable and confirm /unsubscribe fires, toggle flips back
        captured2 = {}
        async def handle_unsub(route):
            if route.request.url.endswith('/unsubscribe'):
                captured2['body']=route.request.post_data
            await route.fulfill(status=200, body='{"ok":true}', headers={'content-type':'application/json'})
        await pg.route('https://fph-push.example.workers.dev/**', handle_unsub)
        await pg.click('button:has-text("Turn off")'); await pg.wait_for_timeout(400)
        assert 'body' in captured2, 'disabling push should POST to /unsubscribe'
        off_text = await pg.locator('#sheet').inner_text()
        assert 'Turn on' in off_text, 'Settings should reflect push is now off'
        print('OK: disable calls /unsubscribe and toggle flips back')

        if errs:
            print('ERRORS:', errs); raise SystemExit(1)
        print('\\nstress21 (push) PASSED')
        await b.close()

asyncio.run(main())
