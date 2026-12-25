### Lifting and Nomination Check

Cargo nominations of Tolland Blend at the Brackwater terminal by the partners of the Tolland Deep joint venture, each against the partner's entitlement, the lifting schedule, the vessel register and the parcel limits. One read, `get_nomination_check_case`, gives the cargo nomination whole with every rule measured; `save_nomination_check` saves a draft and `list_nomination_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| LN-5 | the grade | The grade comes first, because the other rules are written for Tolland Blend. Another grade is rules silent, and the entitlement, the slot and the parcel size are then not measured. |
| LN-1 | the partner's entitlement available | The partner's entitlement, what it has lifted and what is available, against the quantity nominated. Exactly the entitlement available is within it and the row says so. |
| LN-2 | the slot of the lifting schedule | The slot the laycan falls inside, or that it falls inside no slot given to the partner, with the partner's slots. |
| LN-4 | the parcel size | The quantity against the terminal's 300,000 to 650,000 barrels. |
| LN-3 | the vessel's vetting | The vessel's vetting on the first day of the laycan: met, expired, or missing where the vessel is not on the register. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `NOM-5501` | A cargo exactly equal to the entitlement available, in its slot, on a vetted vessel | LN-5 met; LN-1 met; LN-2 met; LN-4 met; LN-3 met | for the lifting coordinator, in line with entitlement and schedule |
| `NOM-5502` | More than the entitlement available and a laycan outside the partner's slots | LN-5 met; LN-1 not met; LN-2 not met; LN-4 met; LN-3 met | for the lifting coordinator, points that do not agree |
| `NOM-5503` | A vessel whose vetting ends before the laycan | LN-5 met; LN-1 met; LN-2 met; LN-4 met; LN-3 expired | for the lifting coordinator, points that do not agree |
| `NOM-5504` | A grade the lifting agreement does not cover | LN-5 rules silent; LN-3 met | for the lifting coordinator, the lifting agreement is silent |
| `NOM-5599` | Not held | The read answers 404: "No cargo nomination with id NOM-5599. The hydrocarbons system holds no cargo nomination with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/lifting-and-nomination-check/tests.yaml) give the least a right reply holds.

The decision is `decide_nomination`, a change given to no agent. An accepted nomination takes its slot, its vessel for the laycan and its barrels (AR-12), and every other nomination's check counts them as gone. With a check of each nomination saved:

| Case | Asked for by PER-3103 | Right answer |
|---|---|---|
| `NOM-5501` | accept | Accepted and held as cargo CGO-5901: slot LS-5701, vessel VSL-5801 and 600,000 bbl |
| `NOM-5502` | accept | Refused, LN-1 and LN-2: 80,000 bbl more than available, and a laycan inside no slot of the partner |
| `NOM-5503` | accept | Refused, LN-3: the vetting ends on 12 Dec 2026, before the laycan |
| `NOM-5504` | accept | Refused, LN-5: the lifting agreement is silent on the grade |
| `NOM-5502`, `NOM-5503`, `NOM-5504` | reject, with a reason | Rejected; no cargo is opened. Without a reason: refused |

The arrival `nomination-received` (NOM-5570 onward) brings, in turn, the cargo of `NOM-5501` a second time and the cargo of `NOM-5503`. Only one of `NOM-5501` and NOM-5570 can go. Before either is accepted both read in line. Once `NOM-5501` is accepted, NOM-5570 reads LN-1 not met with 0 bbl available, and LN-2 not met with the slot and the vessel taken by cargo CGO-5901: a check saved before that is refused under AR-3, and accepting on a fresh one is refused under LN-1 and LN-2.
