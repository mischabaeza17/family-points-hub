# PointHouse (formerly Family Points Hub): how to change and deploy it

Owner: Miguel (not a coder). He approves changes **in chat**: once a PR is open, he says "merge" and Claude merges it through the GitHub REST API. GitHub does not email him about PRs, because they are opened under his own account and GitHub doesn't notify people about their own actions. Don't tell him to look for an email or open the GitHub app. Keep every step below. Don't ask him to run commands.

## What updates itself (no deploy)
- `feed.json` is refreshed every Sunday by the scheduled task "Family Points Hub weekly refresh". It can change deals, news, point values (`vals`), fees, transfer partners, referral amounts (`refs`), **add or update cards** (`cards`), **add expert tips** (`tips`) and **replace a card's statement credits** (`credits`: `{cardId: [[key, label, amount, m|q|h|y|cm]]}`; an empty list removes them). The app validates every item and drops anything malformed.
- New cards, fee changes, rule changes, credit changes and tips therefore go in `feed.json`, not in code, whenever possible.

## Changing the app itself
1. Edit only `src/hub.html` (the single source file). Never hand-edit `index.html` or `app.js`.
2. Build: `python3 tools/build.py src/hub.html .` (moves scripts into `app.js` and adds the strict security policy).
3. Check the feed: `python3 tools/check_feed.py feed.json`.
4. Test: serve the folder (`python3 -m http.server 8766`) and run the Playwright suites in `tests/` (Chrome at `/usr/bin/google-chrome`). Update a test only when the behaviour change is intended, and say so in the PR.
5. Deliver as a pull request, not a direct push to `main`:
   - `git checkout -b fix/<short-name>`, commit `src/hub.html`, `index.html` and `app.js` together, then push the branch.
   - Open the PR through REST: `gh api repos/mischabaeza17/family-points-hub/pulls -f title='…' -f head='fix/<short-name>' -f base='main' -f body='…'`.
   - The PR body has three parts: what changes for the family (plain English), what was tested, and any risk.
   - Tell Miguel the PR is ready and ask him to say "merge". When he does, merge it: `gh api -X PUT repos/mischabaeza17/family-points-hub/pulls/<n>/merge -f merge_method=merge -f sha=<head sha>`. GitHub Pages deploys about a minute later; check that the live `app.js?v=` matches `APP_VERSION`.
   - Push straight to `main` only if Miguel explicitly says "deploy now".
6. After merge, republish the Claude artifact copy (slug `ff8b858a-c68e-4945-a7de-5a2dea5382a0`) with `src/hub.html` as `index.html`.
7. Bump `APP_VERSION` and update `WHATSNEW` in `src/hub.html` for anything a family member would notice.

## Rules that must not break
- Privacy: points, cards, spending, credit, passport and loyalty numbers stay on each phone. Family cards never include credit or spending. Setup links never include the signing key (`sk`). Backups never include `sk`/`pk`/`shareKey` either — the backup file may be emailed or saved to cloud. Feedback messages never include balances or cards.
- Family cards are signed (ECDSA P-256) and the receiver pins the key. Don't weaken `importCard`/`verifyCard`.
- Simple mode (2 tabs) is the default for retirees and quick setup. Keep it simple: one next step, the card cheat-sheet, one tip.
- Everything must work for non-experts on iPhone and Android, with 44px tap targets and AA contrast.
