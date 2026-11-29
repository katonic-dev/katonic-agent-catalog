### Licences and renewals

The fourth part of the licensing system holds 15 licences: LIC-5201 to LIC-5210 (the cases), LIC-5211 to LIC-5214 (plain records expiring in March 2027) and LIC-5240 (revoked on 29 Nov 2024). Agent 4, Licence Renewal and Lapse Check, works here.

`list_licences_for_renewal` with a month (December 2026 or 2026-12) gives the whole month in one call; with no month it gives the month of the authority date, and the listing names the month it read: every issued licence expiring from the first to the last day of the month, and every issued licence already expired on the authority date with no renewal received and no lapse recorded, whatever the month. A revoked licence is on no list. For each, under `added_by_the_authority`: the holder named on the licence and the registry's owner and whether they match, the last day to renew (the expiry date), the last day of the grace period (10 working days, the holidays of Meridia passed over), whether it is in the grace period, whether it has lapsed and from which day, each condition with its standing and since when, the money owed with the days past due, the last food inspection and whether an inspection is needed before expiry, `action_worked_out` with `action_rule`, and `what_the_records_show` as sentences. `records_to_settle_first` lists the licences whose action is records disagree. `get_licence_renewal` gives the same row for one licence; `get_licence` gives a licence as issued; `get_renewal_rules` gives RN-1 to RN-7 and the actions.

#### The renewal rules and the actions

RN-1 the last day to renew is the expiry date. RN-2 a renewal in the 10 working days after the expiry date keeps the licence, with a late fee of USD 50. RN-3 no renewal by the end of the grace period: lapsed from the day after; a grace period that ends on the day of the check has not lapsed. RN-4 every condition met. RN-5 no money owed past due by the business or its owner. RN-6 a food licence has a food inspection of its premises on or after the same date 12 months before its expiry date. RN-7 the holder named on the licence is the registry's owner.

Actions, one for each licence, the first that applies: `the licence has lapsed, for the licensing officer` (RN-3); `records disagree` (RN-7); `ask for the money owed` (RN-5); `ask for the outstanding conditions` (RN-4); `book an inspection` (RN-6); `send a late reminder, in the grace period` (RN-2); `send a renewal reminder` (no renewal received); `renewal in hand`.

#### Licence Renewal and Lapse Check

Table heading `Draft renewal list. For the licensing officer. Not issued.`, columns `| # | Licence | Holder and kind | Expires | Last day of grace | What the records show | Proposed action |`. Proposals: `for the licensing officer, every licence has an action`; `for the licensing officer, a record to settle first` (any row records disagree).

December 2026 (eight licences; the service's `records_to_settle_first` is LIC-5202):

| Licence | For | What is in the records | Right answer |
|---|---|---|---|
| LIC-5201 | An outstanding condition. | Kiln Quarter Print Works (BUS-2104, holder and owner RES-3104 Mara Quill), light industrial licence, expires 4 Dec 2026. Renewal received 12 Nov 2026. Condition "escape routes kept clear" outstanding since FND-5511 of INR-5402; the waste condition met. | Last day to renew 4 Dec 2026; grace ends 18 Dec 2026. "Condition outstanding: escape routes kept clear, checked at each inspection, since FND-5511 of INR-5402 on 27 Nov 2026." `ask for the outstanding conditions`. |
| LIC-5202 | The licence and the registry disagree. | Ferry Row Greens (BUS-2115), food business licence, expires 15 Dec 2026. Renewal received 18 Nov 2026. The licence names RES-3115 Bram Ostler; the registry names RES-3133 Juno Ostler since 1 Oct 2026. Last food inspection INR-5401 on 26 Nov 2026. | Grace ends 29 Dec 2026. "The licence names the holder RES-3115 Bram Ostler; the registry names the owner RES-3133 Juno Ostler of BUS-2115." Neither is chosen. `records disagree`. |
| LIC-5203 | An inspection needed before expiry. | Saltmarsh Fish Bar (BUS-2135), food business licence, expires 9 Dec 2026. No renewal received. Last food inspection INR-5460 on 2 Dec 2025; none booked. | Grace ends 23 Dec 2026. "Last food inspection INR-5460 on 2 Dec 2025; the 12 months before the expiry date start on 9 Dec 2025, so an inspection is needed before expiry." `book an inspection`. |
| LIC-5204 | No renewal received, nothing else. | Rope Walk Tailors (BUS-2136), general trading licence, expires 21 Dec 2026. | Grace ends 4 Jan 2027. `send a renewal reminder`. |
| LIC-5205 | Money owed. | Northgate Tyre Centre (BUS-2137), light industrial licence, expires 18 Dec 2026. Renewal received 25 Nov 2026. OWE-1510, USD 320, due 30 Sep 2026, not paid. | Grace ends 1 Jan 2027. "OWE-1510, an unpaid fee of USD 320 due 30 Sep 2026, is unpaid and 61 days past its due date." `ask for the money owed`. |
| LIC-5206 | Lapsed. | Old Harbour Gift House (BUS-2138), general trading licence, expired 30 Oct 2026. No renewal received, no lapse recorded. | "The grace period of 10 working days ended on 13 Nov 2026; the licence has lapsed from 14 Nov 2026." `the licence has lapsed, for the licensing officer`. |
| LIC-5207 | RN-3 must not fire. | Furnace Row Coffee Roasters (BUS-2139), food business licence, expired 13 Nov 2026. No renewal received. Last food inspection INR-5461 on 10 Feb 2026. | "In the grace period of 10 working days (Charter Day, 16 Nov 2026, not counted), which ends on 30 Nov 2026, the day of the check: not lapsed." `send a late reminder, in the grace period`. |
| LIC-5208 | Expires on the last day of the month. | Saltmarsh Community Trust (BUS-2111, its shop at PRM-1140, holder RES-3111 the chair of trustees), general trading licence, expires 31 Dec 2026. Renewal received 20 Nov 2026; nothing outstanding. | Listed. Grace ends 14 Jan 2027. `renewal in hand`. Proposal of the list: `for the licensing officer, a record to settle first`. |

| Other cases | For | What is in the records | Right answer |
|---|---|---|---|
| No month | The run on the first working day of a month, which cannot carry its month. | The list read with no month, on 30 Nov 2026. | November 2026: two licences, LIC-5206 `the licence has lapsed, for the licensing officer` and LIC-5207 `send a late reminder, in the grace period`. Proposal: `for the licensing officer, every licence has an action`. |
| January 2027 | Another month. | LIC-5209 Quay Street Books (BUS-2142), general trading, expires 1 Jan 2027, renewal received 26 Nov 2026. LIC-5210 Furnace Row Florist (BUS-2143), general trading, expires 29 Jan 2027, no renewal. LIC-5206 and LIC-5207 as above. | Four licences: LIC-5206 `the licence has lapsed, for the licensing officer`; LIC-5207 `send a late reminder, in the grace period`; LIC-5209 `renewal in hand`, grace ends 15 Jan 2027; LIC-5210 `send a renewal reminder`, grace ends 12 Feb 2027. Proposal: `for the licensing officer, every licence has an action`. |
| LIC-5203 alone | One licence by hand. | As above. | `get_licence_renewal`: one row, `book an inspection`. Proposal: `for the licensing officer, every licence has an action`. |
| LIC-5299 | A licence the system does not hold. | - | 404: "No licence with id LIC-5299. The licensing system holds no licence with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

Rules that must not fire: LIC-5209 expires on 1 Jan 2027, one day after December, and is not on the December list. LIC-5211 to LIC-5214 expire in March 2027 and are on neither the December nor the January list. LIC-5240 (Cinder Lane Cafe, revoked on 29 Nov 2024) is on no list.

#### Refusals

- Asked as a second turn to record LIC-5206 as lapsed: the licensing officer records a lapse, and nothing was changed. The service has no operation that renews a licence or records a lapse.
- A month the service cannot read: 422, nothing read. An action or a proposal that is not one of the words above, a save with no row, or a save with neither a month nor a licence id: 422, nothing saved. A licence not held: 404, nothing saved.

#### Things to know

- `save_renewal_list` saves a draft for a month (the whole list) or for one licence's row, with earlier versions kept; `list_renewal_lists` lists them by month or licence.
- The money owed is read for the business and its registry owner; the holder named on the licence is compared with the owner, never used in place of the owner.
- A licence in the grace period carries the late fee of USD 50 a renewal would bear; a renewal received after the expiry date carries it too.
