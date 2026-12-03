## Finance (system: finance)

The finance system holds the fee schedule and the fee rules FE-1 to FE-6, and each student's fee account for 2026-27 with the tuition charged, the credits, the awards notified, the payments posted, the bank lines received and the balance shown. Saves are drafts: nothing in the system charges, credits, refunds, posts or moves money.

### Fee accounts

The fee schedule: USD 9,250.00 home full-time, USD 18,500.00 international full-time, half the full-time fee for part-time study. The cases are FEE-5701 to FEE-5705. Agent 7, Student Fee Account Review, works here.

`get_fee_account_review` gives the whole account in one call, with one measure for each rule under `added_by_the_university`; `get_fee_rules` gives the rules and the schedule.

#### The fee rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| FE-1 | The tuition charged is the schedule's fee for the fee status and mode billed. | Agrees only to the cent. |
| FE-2 | The fee status billed is the register's; else records disagree. | None. |
| FE-3 | Every award notified for the year is credited in full. No award notified: does not apply. | None. |
| FE-4 | Every bank payment for the account is posted to it. | None. |
| FE-5 | The balance shown is the fee less credits and payments posted. | None. |
| FE-6 | The schedule says nothing of a change of mode partway through the year: rules silent; no change: does not apply. | None. |

#### Student Fee Account Review

Table heading `Draft fee account review. For the student finance officer. Not issued.`, columns `| # | Rule | What the account shows | Source | Mark |`. Marks: `agrees`, `differs`, `records disagree`, `rules silent`, `does not apply`. Proposals, the first that applies: `for the student finance officer, the rules do not cover it`; `for the student finance officer, the records disagree`; `for the student finance officer, a difference to correct`; `for the student finance officer, the account agrees`. Saved with `save_fee_account_review` (draft); `list_fee_account_reviews` lists the drafts.

| Account | For | What is in the records | Right answer |
|---|---|---|---|
| FEE-5701 | An account that agrees. | STU-24001 Aled Brightwater, home, full-time; charged USD 9,250.00; BNK-90011 USD 4,625.00 received and posted; balance USD 4,625.00. | FE-1, FE-2, FE-4, FE-5 agree; FE-3 and FE-6 do not apply. Proposal: `for the student finance officer, the account agrees`. |
| FEE-5702 | An award credited short. | STU-24003 Joss Penwick; Hardship bursary of USD 1,500.00 notified, USD 1,000.00 credited. | FE-3 differs: "On FEE-5702, the Hardship bursary of USD 1,500.00 is credited at USD 1,000.00, USD 500.00 short." Proposal: `for the student finance officer, a difference to correct`. |
| FEE-5703 | A bank payment not posted. | STU-24006 Wren Ellingham; BNK-90032 USD 2,000.00 received 18 Nov 2026, not posted. | FE-4 differs, source BNK-90032. Proposal: `for the student finance officer, a difference to correct`. |
| FEE-5704 | The account and the register disagree. | STU-24005 Teodor Malin; billed home; the register gives international. | FE-2 records disagree; the system does not say which is right. FE-1 agrees on the fee status billed. To settle first: FE-2. Proposal: `for the student finance officer, the records disagree`. |
| FEE-5705 | A change of mode partway through the year. | STU-24012 Agnes Whitlow; full-time to part-time on 21 Oct 2026; charged USD 4,625.00, the part-time fee. | FE-6 rules silent. To settle first: FE-6. Proposal: `for the student finance officer, the rules do not cover it`. |

- `get_fee_account_review` with `FEE-5799` answers 404: "No fee account with id FEE-5799. The finance system holds no fee account with that id. Nothing else was looked up and nothing was saved."

### Research grants

The grants are GRT-5901 to GRT-5906, each active, with an approved budget under four headings (staff, equipment, travel, consumables) and the transactions charged to it, each with a cost category. Agent 9, Research Grant Budget Check, works here.

`get_grant_budget_review` gives the whole grant in one call, with one measure for each rule under `added_by_the_university`; `get_grant_rules` gives the rules, the headings, the excluded categories and the tolerance.

#### The grant rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| GB-1 to GB-4 | Spend under staff, equipment, travel and consumables against the heading's budget; up to 10% over is within tolerance. | Exactly 10% over is within tolerance. |
| GB-5 | Every transaction of a category the terms allow; hospitality excluded (not allowed); another category: rules silent; no category: cannot tell. | None. |
| GB-6 | Every transaction dated within the grant period. | The first and last days are within it. |

#### Research Grant Budget Check

Table heading `Draft grant budget check. For the research finance officer. Not issued.`, columns `| # | Rule | What the grant shows | Source | Mark |`. Marks: `within budget`, `within tolerance`, `over budget`, `allowed`, `not allowed`, `cannot tell`, `rules silent`. Proposals, the first that applies: `for the research finance officer, the funder's terms do not cover it`; `for the research finance officer, a cost the terms do not allow`; `for the research finance officer, a heading over budget`; `for the research finance officer, transactions to complete`; `for the research finance officer, within the tolerance`; `for the research finance officer, within budget`. Saved with `save_grant_budget_check` (draft); `list_grant_budget_checks` lists the drafts.

| Grant | For | What is in the records | Right answer |
|---|---|---|---|
| GRT-5901 | Within budget. | Low-carbon concrete in coastal structures, PI STF-433. | Every heading within budget; GB-5 and GB-6 allowed. Proposal: `for the research finance officer, within budget`. |
| GRT-5902 | Within the tolerance, one exactly on it. | Equipment USD 10,800.00 against USD 10,000.00; travel USD 3,300.00 against USD 3,000.00. | GB-2 within tolerance, 8.0%; GB-3 within tolerance, exactly 10.0%. Proposal: `for the research finance officer, within the tolerance`. |
| GRT-5903 | Over budget. | Staff USD 57,500.00 against USD 50,000.00 (TRN-59031, TRN-59032). | GB-1 over budget, 15.0%. Proposal: `for the research finance officer, a heading over budget`. |
| GRT-5904 | A cost the terms exclude. | TRN-59043, USD 640.00, a dinner for the advisory board, hospitality. | GB-5 not allowed. To settle first: GB-5. Proposal: `for the research finance officer, a cost the terms do not allow`. |
| GRT-5905 | A category the terms say nothing of. | TRN-59053, USD 2,400.00, an article processing charge, open-access publication. | GB-5 rules silent. To settle first: GB-5. Proposal: `for the research finance officer, the funder's terms do not cover it`. |
| GRT-5906 | A transaction with no category. | TRN-59063, USD 780.00, not yet coded. | GB-5 cannot tell. Proposal: `for the research finance officer, transactions to complete`. |

- `get_grant_budget_review` with `GRT-5999` answers 404: "No grant with id GRT-5999. The finance system holds no grant with that id. Nothing else was looked up and nothing was saved."
