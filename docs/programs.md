# Family Points Hub — program coverage index

What the app recognises today, what's genuinely missing, and what's deliberately out of scope.

Last reviewed: Dec 3, 2026. Sources checked: TPG, NerdWallet, AwardWallet, point.me, Doctor of Credit, issuer pages.

## 1. Transferable bank currencies (the "flexible" ones)

| Code | Program | Status | Notes |
|------|---------|--------|-------|
| `UR` | Chase Ultimate Rewards | ✅ in catalog | 2.05¢ valuation |
| `MR` | Amex Membership Rewards | ✅ in catalog | 2.00¢ |
| `C1` | Capital One Miles | ✅ in catalog | 1.85¢ |
| `TY` | Citi ThankYou | ✅ in catalog | 1.90¢ |
| `WF` | Wells Fargo Rewards | ✅ in catalog | 1.75¢ |
| `BILT` | Bilt Points | ✅ in catalog | 2.20¢ |
| `CASH` | Cash back (generic) | ✅ in catalog | 1.00¢ baseline |

**Coverage: complete.** These are the only US-issuer bank currencies with transfer-partner networks worth tracking. (Discover, US Bank Smartly, BoA Travel Rewards all pay cash back or statement credits and fit under `CASH`.)

## 2. Airline programs

| Code | Program | In `CUR` | Transfer in from |
|------|---------|----------|------------------|
| `UA` | United MileagePlus | ✅ | UR, BILT |
| `AA` | American AAdvantage | ✅ | TY, Bilt (via statement credit) |
| `DL` | Delta SkyMiles | ✅ | MR |
| `WN` | Southwest Rapid Rewards | ✅ | UR |
| `B6` | JetBlue TrueBlue | ✅ | UR, MR, TY |
| `AS` | Alaska/Hawaiian Atmos | ✅ | BILT, MR (post-merger) |
| `AC` | Air Canada Aeroplan | ✅ | UR, MR, C1, BILT, WF |
| `AVIOS` | Avios (BA/Iberia/Qatar/Aer Lingus pool) | ✅ | UR, MR, C1, TY, BILT, WF |
| `FB` | Air France-KLM Flying Blue | ✅ | UR, MR, C1, TY, BILT, WF |
| `VS` | Virgin Atlantic Flying Club | ✅ | UR, MR, C1, TY, BILT |
| `AMTK` | Amtrak Guest Rewards | ✅ | (earn-only, not a transfer target) |
| `SQ` | Singapore KrisFlyer | ❌ MISSING — adding | UR, MR, C1, TY |
| `QF` | Qantas Frequent Flyer | ❌ MISSING — adding | MR, C1 |
| `NH` | ANA Mileage Club | ❌ MISSING — adding | MR |
| `CX` | Cathay Asia Miles | ❌ MISSING — adding | MR, TY |
| `EK` | Emirates Skywards | ❌ MISSING — adding | UR, MR, C1 |
| `EY` | Etihad Guest | ❌ MISSING — adding | MR, TY, C1 |
| `AV` | Avianca LifeMiles | ❌ MISSING — adding | MR, C1, TY |
| `TK` | Turkish Miles&Smiles | ❌ MISSING — adding | C1, TY, Marriott |
| `AER` | Aer Lingus AerClub | 🟡 covered by Avios pool | keeps things simple; Aer Lingus Avios ≠ BA Avios but the pool rule is close enough for a family app |

**Deliberately out:** AeroMexico (poor value, rarely used), El Al Matmid (niche), Hawaiian as a standalone (merged into Alaska Atmos), Finnair Plus (shutting down in 2027), Korean SkyPass (no longer a US bank partner).

## 3. Hotel programs

| Code | Program | In `CUR` | Transfer in from |
|------|---------|----------|------------------|
| `HH` | Hilton Honors | ✅ | MR, BILT |
| `MAR` | Marriott Bonvoy | ✅ | UR, MR, BILT |
| `HY` | World of Hyatt | ✅ | UR, BILT |
| `IHG` | IHG One Rewards | ✅ | UR, BILT |
| `WYN` | Wyndham Rewards | ✅ | C1, TY |
| `CH` | Choice Privileges | ✅ | MR, C1, TY, WF |
| `ACC` | Accor ALL | ✅ | C1, TY |

**Coverage: complete for anyone a US family actually earns with.** Radisson Rewards, Best Western, Jumeirah, Shangri-La, Melia, Omni Select — out of scope unless a family member asks.

## 4. Credit cards

Current catalog: 42 cards. Current breakdown:

| Issuer | Count | What's covered |
|--------|-------|----------------|
| Chase | 7 | Sapphire Preferred, Reserve, Freedom Unlimited, Freedom Flex, United Explorer, Southwest Plus/Priority, Marriott Boundless, Hyatt, IHG One Premier |
| Amex | 9 | Gold, Platinum, Blue Cash Preferred/Everyday, Hilton (3 tiers), Delta (2 tiers) |
| Capital One | 3 | Venture X, Venture, Savor |
| Citi | 6 | Strata Premier, Double Cash, Custom Cash, AAdvantage Platinum Select, Costco |
| Wells Fargo | 1 | Autograph |
| BoA | 3 | Atmos Ascent, Atmos Summit, generic BoA |
| Barclays | 1 | JetBlue Plus |
| FNBO | 1 | Amtrak Preferred |
| Bilt | 4 | Blue, Obsidian, Palladium, (old discontinued) |

**Biggest gaps — adding:**

- **Chase Ink Business lineup** — Ink Business Preferred (the UR workhorse for small businesses), Ink Business Unlimited (1.5x everything), Ink Business Cash (5x office supplies). Any family running an LLC, Etsy shop, consulting side gig, etc. should hold one.
- **Amex Business Platinum / Business Gold** — the business companions to the personal Plat/Gold; both earn MR at scale.
- **Amex Marriott Bonvoy Brilliant (personal)** — premium Marriott card with 15 elite nights and a free night.
- **Amex Delta SkyMiles Reserve** — the top Delta card, Companion Certificate above $250k spend.
- **Citi Strata Elite** — new 2026 premium Citi card, 12x on cititravel.com hotels.
- **Capital One SavorOne / Quicksilver / VentureOne** — the no-fee tier, common starter cards.
- **Chase World of Hyatt Business** — unlocks Hyatt elite nights for business spend.
- **BoA Premium Rewards / Premium Rewards Elite** — the Preferred Rewards 75% bonus is massive for households with BoA/Merrill.
- **Wells Fargo Autograph Journey** — premium WF Rewards card with 5x on hotels direct.

**Deliberately out:** Robinhood Gold (invite-only, tiny population), Apple Card (lightweight cash back, no transfer), Fidelity 2% (flat cash back), PenFed Honors (niche), Navy Federal cards (military-only), USAA Eagle lineup (new 2026, military-adjacent), store cards (Target RedCard, Amazon Store, Synchrony lineup).

## 5. What cannot be in the catalog alone

A few things only make sense with the person's own data:

- **Status / elite tiers** — Marriott Titanium, Hyatt Globalist, Delta Diamond, etc. User enters as traits.
- **Companion certificates / free night certificates** — tracked in `p.certs` per person.
- **Co-brand small-biz cards under an EIN** — treated the same as personal cards; user picks.

## 6. Coverage summary for the current family

Based on what's been mentioned in this app's setup conversations:

- Miguel: Chase lineup (CSP, CFU/CFF), some Amex, some Capital One. All covered.
- Shelly: whatever she holds; all common US cards covered after this PR lands.
- Retired parents: likely just one or two cash-back cards + a Marriott or Hilton. Covered.
- Sister: TBD.

If anyone holds something exotic (a credit-union card, an Apple Card, a store card), it goes under "Other programs" (`p.other` — tracker for any non-catalog card) rather than bloating the main catalog.

## 7. How the index stays current

- `feed.json` carries weekly updates to point valuations, fees, transfer partners, referral amounts, and can add new cards without a code deploy.
- Anything requiring a new `CUR` code (new transferable currency) or a structural change needs a code PR.
- The Sunday scheduled task researches updates and updates `feed.json` automatically; its task description notes which files to touch.
