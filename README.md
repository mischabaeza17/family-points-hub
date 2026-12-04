# PointHouse

*Your family's points, all in one place.* (Formerly Family Points Hub.)

A free app for the family's travel points, cards, trips and credit health, with a shared family hub for pooling, gifting and referrals. It works on Android and iPhone. No accounts, no coding, nothing to maintain.

## For family members
1. Open the link Miguel sends you.
2. **Install it:** Android (Chrome): ⋮ → *Install app*. iPhone (Safari): Share → *Add to Home Screen*.
3. Tap **Set up my profile** and answer the 3-minute questions.
4. Add points: **Trips → Import** (screenshots or a statement) or type them in.
5. Tap **Share my family card** and send it to the family chat.
6. Tap **Phone reminders** so your calendar reminds you after work (6 PM the evening before).

## Privacy
Your profile is saved only on your phone. Credit answers, spending and fee dates never leave it. A family card shares only your name, airlines and hotels, card names, and the balances, goals and trips you choose.

## Keeping it current
A Claude scheduled task runs every Sunday evening. It updates transfer bonuses, rule changes, card fees and point values in `feed.json`, so nobody needs to edit anything. To change how the app works, ask Claude in Miguel's account.

Educational tool, not financial advice. Check current terms with each issuer.

## Making app changes (for Claude or anyone helping)
- The app source is one file: `src/hub.html`. Edit that, never `index.html` or `app.js` directly.
- Then run `python3 tools/build.py src/hub.html .` It writes `index.html` and `app.js` with a strict security policy (no inline scripts allowed).
- Run the tests in `tests/` (Playwright + Chrome), then commit `src/hub.html`, `index.html` and `app.js` together.
- The weekly refresh only edits `feed.json`. Every feed item is checked when the app loads, and bad items are dropped.
