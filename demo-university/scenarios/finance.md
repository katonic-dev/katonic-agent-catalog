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
