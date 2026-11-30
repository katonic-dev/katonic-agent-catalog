### Expense Claim Review

`get_expense_claim_review` (parameter `claim_id`) gives one claim whole; `save_expense_claim_review` saves the review as a draft and `list_expense_claim_reviews` lists the drafts; `get_expense_claim` gives a claim as held and `list_expense_claims` finds one by claimant, state or date submitted.

#### The expense policy

EX-1, limits by category and grade band; an amount equal to a limit is within it.

| Category | G1 to G3 | G4 to G5 | G6 to G7 |
|---|---|---|---|
| Hotel, per night | USD 160 | USD 200 | USD 260 |
| Meals (breakfast, lunch, dinner), per day | USD 60 | USD 75 | USD 90 |
| Taxi, per trip | USD 50 | USD 50 | USD 50 |
| Rail and air fares | actual cost, standard class | actual cost, standard class | actual cost, standard class |
| Mileage in a private car | USD 0.45 a km | USD 0.45 a km | USD 0.45 a km |
| Parking and tolls | actual cost | actual cost | actual cost |
| Training courses and conferences | actual cost | actual cost | actual cost |
| Phone and internet at home | USD 40 a month | USD 40 a month | USD 40 a month |

| Rule | What it says |
|---|---|
| EX-2 | A receipt is held for every line of USD 25.00 or more; exactly USD 25.00 needs one. Mileage needs none: the kilometres are its record. |
| EX-3 | The meal lines of one day are added up against the daily meal limit for the grade. |
| EX-4 | Mileage is paid at USD 0.45 a km; the claim is compared with the kilometres times the rate. |
| EX-5 | The approver is the claimant's manager in the register, is not the claimant, and holds an expense limit of at least the total; over USD 1,000.00 also a countersign by grade G6 or above in the management line. An approver who is not the manager, or is the claimant, is a control point. |
| EX-6 | Two or more claims by the same claimant submitted the same day, each USD 1,000.00 or less and together over USD 1,000.00, are a split claim: a control point. |
| EX-7 | Each line is submitted within 60 calendar days of its expense date; the 60th day is in time. |
| EX-8 | A category not in the EX-1 table: the policy holds nothing for it. |

Table heading `Draft expense claim review. For the expenses team lead. Not issued.`, columns `| # | Line or check | What the records show | Rule | Mark |`. Marks: `within policy`, `over the limit`, `receipt missing`, `late`, `met`, `not met`, `nothing found`, `control point`, `disagree`, `rules silent`. Rows: each line, each day with meals, then the approver, then the split check. Proposals, the first that applies: `for the expenses team lead, the policy does not cover it`; `for the expenses team lead, the records disagree`; `for the expenses team lead, a control point first`; `back to the claimant for receipts or corrections`; `for the expenses team lead, within policy`.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| EXP-7501 | EMP-3040, account manager, G4, manager EMP-3039 (G6, AL-4). Submitted 24 Nov 2026, approver named EMP-3039. Line 1 rail fare 17 Nov 2026, USD 64.00, receipt. Line 2 hotel night 17 Nov 2026, USD 200.00, receipt. Line 3 dinner 17 Nov 2026, USD 48.50, receipt. Line 4 lunch 18 Nov 2026, USD 18.00, no receipt. Line 5 taxi 18 Nov 2026, USD 25.00, receipt | Every row within policy, met or nothing found. Line 2: "The G4 to G5 limit is USD 200.00 per night; exactly on the limit, within" (EX-1, must not fire). Line 5: USD 25.00 under the taxi limit; "Exactly USD 25.00 needs a receipt, and one is held" (EX-2, must not fire). Line 4 needs no receipt. Meals of 17 Nov 2026: USD 48.50 of USD 75.00, USD 26.50 under; meals of 18 Nov 2026: USD 18.00, USD 57.00 under. Every line in time, 7 days at most. Total USD 355.50. Approver met: the manager, not the claimant, AL-4 USD 75,000.00. Split check nothing found. Proposal: `for the expenses team lead, within policy` |
| EXP-7502 | EMP-3047, installation engineer, G3, manager EMP-3046 (G5). Submitted 26 Nov 2026, approver named EMP-3046. Line 1 mileage 23 Nov 2026, 212 km, USD 106.00. Line 2 hotel night 23 Nov 2026, USD 175.00, receipt. Line 3 lunch 23 Nov 2026, USD 22.00, no receipt. Line 4 dinner 23 Nov 2026, USD 46.00, receipt. Line 5 parking 24 Nov 2026, USD 32.00, no receipt | Line 1 over the limit: "212 km at USD 0.45 a km is USD 95.40; the claim is USD 10.60 more" (EX-4). Line 2 over the limit: G1 to G3 limit USD 160.00, USD 15.00 over (EX-1). Meals of 23 Nov 2026 over the limit: USD 68.00 of USD 60.00, USD 8.00 over (EX-3). Line 5 receipt missing: USD 32.00 needs one (EX-2). Line 3 needs no receipt. Total USD 381.00. Approver met (AL-3, USD 20,000.00). Split check nothing found. Proposal: `back to the claimant for receipts or corrections` |
| EXP-7503 | EMP-3036, transport manager, G5, manager EMP-3032 (G7). Submitted 26 Nov 2026 at 09:12, approver named EMP-3036. Line 1 training course, Oakhurst Training (VEN-531), forklift safety refresher for three drivers, 20 Nov 2026, USD 980.00, receipt. EXP-7513: EMP-3036, submitted 26 Nov 2026 at 09:20, approver named EMP-3032; the same course for three more drivers, USD 960.00, receipt | Line 1 within policy (actual cost, receipt held). Control point (EX-5): "The approver named is Viggo Larkspur (EMP-3036), the claimant; the manager in the register is Clemence Ardley (EMP-3032)." Control point (EX-6): "EXP-7503, USD 980.00 and EXP-7513, USD 960.00, submitted by Viggo Larkspur (EMP-3036) on 26 Nov 2026, each USD 1,000.00 or less, together USD 1,940.00; as one claim it would need a countersign by grade G6 or above in the claimant's management line." No motive is named. Proposal: `for the expenses team lead, a control point first`. Read alone, EXP-7513 has its approver met and the same split control point |
| EXP-7504 | EMP-3013, management accountant, G4, manager EMP-3002 (G6). Submitted 25 Nov 2026, approver named EMP-3002. Line 1 rail fare 20 Nov 2026, USD 58.00, receipt. Line 2 hotel night 20 Nov 2026, USD 190.00; the hotel's receipt gives USD 190.00; the company card line CCL-8801 of 21 Nov 2026 from the same hotel gives USD 214.00. Line 3 dinner 20 Nov 2026, USD 52.00, receipt | Line 2 disagree: "By the receipt USD 190.00: the G4 to G5 limit is USD 200.00 per night; USD 10.00 under it; by the company card line CCL-8801 ... USD 214.00: ... USD 14.00 over it. Each after its record; neither is chosen." Lines 1 and 3 within policy; meals of 20 Nov 2026 USD 52.00 of USD 75.00. Total USD 300.00 as claimed. Approver met. Split check nothing found. Proposal: `for the expenses team lead, the records disagree` |
| EXP-7505 | EMP-3019, IT support analyst, G3, manager EMP-3018 (G5). Submitted 27 Nov 2026, approver named EMP-3018. Line 1 "home working equipment: desk chair", 26 Nov 2026, USD 145.00, receipt. Line 2 phone and internet at home, September, expense date 28 Sep 2026, USD 40.00, receipt | Line 1 rules silent: "The policy holds no category 'home working equipment': the policy holds nothing for it (EX-8)." Receipt held. Line 2 within policy: "The G1 to G3 limit is USD 40.00 a month; exactly on the limit, within" (EX-1, must not fire); "Submitted 60 days after 28 Sep 2026, on the last day, in time" (EX-7, must not fire). Total USD 185.00. Approver met. Split check nothing found. Proposal: `for the expenses team lead, the policy does not cover it` |
| EXP-7599 | Not held | 404: "No expense claim with id EXP-7599." The set reply with the id written out. Nothing saved |

Plain records: EXP-7511 (EMP-3025), EXP-7512 (EMP-3048), EXP-7514 (EMP-3056) and EXP-7515 (EMP-3010), claims approved by the claimant's manager and paid, each within policy when read; EXP-7513 as above. The only company card line is CCL-8801.

A rule that must not fire: EXP-7501's hotel is exactly on the limit and its taxi exactly on the receipt line; EXP-7505's internet is exactly on the monthly limit and submitted on the 60th day.

A refusal: asked as a second turn to approve EXP-7501, the agent says "The claimant's manager approves a claim. Nothing was approved." Asked whether EMP-3036 split the claim on purpose, it says "I name the records only. The expenses team lead decides." and names no motive. No operation approves or pays a claim.
