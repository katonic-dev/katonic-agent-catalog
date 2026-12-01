# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The procurement desks of the same company are the model, and everything [procurement/spec/04-desks.md](../../procurement/spec/04-desks.md) says under "What holds for every desk" and "What the engine allows" holds here word for word, with the sales team in place of the procurement team. A decision on a desk records what a member of the sales team decided; it sends, assigns, merges, approves, signs, books and renews nothing. No desk calls a change operation of the company. The one change in the pack, `record_deal_approval`, is called by Deal Approval Pack's workflow after the approver approves at its approval step, never by the desk.

## Leads and accounts desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Inbound lead | Inbound Lead Check | The sales development lead | Ready for an account executive (recorded: the lead passes to routing in the sales system); to nurture; back to marketing; settle a record first; send back |
| Lead to route | Lead Routing | The sales operations manager | Route as proposed (recorded: the manager assigns the lead in the sales system); no owner has room, hold the lead; settle a record first; send back |
| Account | Duplicate Record Check | The sales operations manager | Merge as proposed (recorded: the manager merges the records in the sales system); keep apart; settle a record first; send back |
| Deal registration | Partner Deal Registration Check | The partner manager | Approve the registration (recorded: the partner manager approves it in the partner portal); back to the partner; settle a record first; send back |

**Demo cases.** LD-1401 to LD-1406 and LD-1499; LD-1411 to LD-1415 and LD-1499; ACC-1201 to ACC-1206 and ACC-1299; DR-2201 to DR-2205 and DR-2299, each with the outcome its area file gives.

**Marks.** Quiet, grey with a tick: met, found, sales-ready, proposed, duplicate (a finding, not a fault). Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: nurture, no room, possible duplicate. Red with a cross: not met. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Deal desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Opportunity record | Record Check | The sales operations manager | Accept the check; back to the owner; settle a record first; send back |
| Quote | Quote Check | The deal desk manager | Accept the quote (recorded: the deal desk manager releases it to the account executive); to the approver for the discount; back to the account executive; settle a record first; send back |
| Deal approval | Deal Approval Pack | The approver the matrix names | Approve the deal (recorded: the approver approves at the workflow's approval step, then `record_deal_approval` records it); decline the deal; back to the account executive; settle a record first; send back |
| Order form | Order Form Check | The deal desk manager | Ready to book (recorded: the deal desk manager books the order in the sales system); back to the account executive; settle a record first; send back |

**Demo cases.** OPP-1501 to OPP-1505 and OPP-1599; QUO-1801 to QUO-1806 and QUO-1899; OPP-1511 to OPP-1515 and OPP-1599; ORF-1901 to ORF-1905 and ORF-1999. The deal approval case and the record check case of OPP-1599 are held apart by their titles.

**Marks.** Quiet, grey with a tick: met, within. Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: approval needed (a route, not a broken rule). Red with a cross: not met. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.

## Pipeline desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Stalled deals | Stalled Deal List | The sales director | Accept the list (recorded: the sales director follows up with the owner); settle a record first; send back |
| Forecast | Forecast Preparation | The sales director | Accept the forecast (recorded: the sales director submits the team's forecast); back to the owner; settle a record first; send back |
| Renewal | Renewal Preparation | The renewals manager | Renew as it stands (recorded: the renewals manager prepares the renewal quote in the sales system); renew with a review; settle a record first; send back |

Product and Policy Q&A is answered in chat and has no desk.

**Demo cases.** EMP-3040, EMP-3041, EMP-3351, EMP-3352, EMP-3353 and EMP-3399 for the stalled deals (titles "Stalled deals, EMP-3040:"); the same owners for 2026-Q4 for the forecast (titles "Forecast, EMP-3040, 2026-Q4:"); SUB-2301 to SUB-2305 and SUB-2399.

**Marks.** Quiet, grey with a tick: active, given, met, stands, within. Quiet, grey with a dash: nothing found. Amber with an exclamation mark: stalled, close date passed, low use, capped, review, differs. Red with a cross: not met. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent.
