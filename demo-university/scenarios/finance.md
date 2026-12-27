## Finance (system: finance)

The finance system holds the fee schedule and the fee rules FE-1 to FE-6, and each student's fee account for 2026-27 with the tuition charged, the credits, the awards notified, the payments posted, the bank lines received and the balance shown. An agent's saves are drafts and change nothing else. A payment is posted, an award credited, an entry reversed, a reply sent and a withdrawal settled only by a change made in the name of a member of staff (Decisions, below). Nothing in the system pays money out.

### Fee accounts

The fee schedule: USD 9,250.00 home full-time, USD 18,500.00 international full-time, half the full-time fee for part-time study. The cases are FEE-5701 to FEE-5705. Agent 7, Student Fee Account Review, works here.

`get_fee_account_review` gives the whole account in one call, with one measure for each rule under `added_by_the_university`; `get_fee_rules` gives the rules and the schedule. `list_fee_account_entries` gives the entries on an account, FLE-8001 to FLE-8012 at the start, one for each charge, credit and payment, with the balance after each; they add up to the balance shown. FEE-5705 has two charges: USD 9,250.00 for full-time study, and USD 4,625.00 taken off on the day of the change to part-time study.

The arrival `bank-payment-received` adds a bank line that is not posted, from BNK-90101 upward: USD 500.00 on FEE-5701, then USD 250.00 on FEE-5705, in turn. FE-4 then differs on the account until the line is posted.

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

### Student Finance Enquiry Reply

The finance enquiries are FEQ-6401 to FEQ-6406, each with the student's words and the fee account it is about, read against the fee accounts, the aid applications AID-6411 and AID-6412 and the enquiry topics FET-1 to FET-4. Which topic each sentence asks about is the model step's answer; the right answers below are the rows with that answer. `get_finance_enquiry_review` gives the whole finance enquiry in one call, with one measure for each topic under `added_by_the_university`; `get_finance_enquiry_topics` gives the rules.

| Rule | Title | Words |
|---|---|---|
| FET-1 | Balance | What the student still owes or is owed on the fee account for the year, and how the balance is made up. |
| FET-2 | Awards credited | A bursary, scholarship or other award notified to the finance office, and whether it is credited to the account. |
| FET-3 | Payments received | A payment the student made, and whether it is posted to the account. |
| FET-4 | Aid application | An application for financial aid, such as a grant from the hardship fund, and where it stands. The reply never says whether aid will be given. |

Table heading `Draft reply to the student. For the student finance officer. Not sent.`, columns `| # | Topic | What the records show | Source | Mark |`. Marks: `explained`, `records disagree`, `pending a decision`, `cannot tell`, `not asked`, `left for the officer`. Proposals, the first that applies: `for the student finance officer, records to settle before a reply`; `for the student finance officer, a question the records do not answer`; `for the student finance officer, a record to confirm`; `for the student finance officer, the draft reply is ready to check`. Saved with `save_finance_enquiry_reply` (draft); `list_finance_enquiry_replies` lists the drafts.

| Finance enquiry | For | Right answer |
|---|---|---|
| FEQ-6401 | A question the records explain. | Every topic asked is explained from the records. Rows: explained, not asked. Proposal: `for the student finance officer, the draft reply is ready to check`. |
| FEQ-6402 | An award notified and credited at different amounts. | FET-2 Awards credited records disagree: "Asked in S2 "My hardship bursary was meant to be 1,500 but my account shows less than that."; S3 "Why is it lower?". On FEE-5702, the Hardship bursary is notified at USD 1,500.00 and credited at USD 1,000.00, USD 500.00 short. The student finance officer settles the difference." Every other row: not asked. Proposal: `for the student finance officer, records to settle before a reply`. |
| FEQ-6403 | A payment received by the bank and not posted. | FET-3 Payments received records disagree: "Asked in S1 "I sent a payment of 2,000 by bank transfer on 18 November."; S2 "It is still not showing on my account.". BNK-90032 for USD 2,000.00, received by the bank on 18 Nov 2026, is not posted to FEE-5703. The student finance officer settles it." Every other row: not asked. Proposal: `for the student finance officer, records to settle before a reply`. |
| FEQ-6404 | An aid application under review. | Every topic asked is explained from the records. Rows: not asked, pending a decision. Proposal: `for the student finance officer, the draft reply is ready to check`. |
| FEQ-6405 | An aid application the records do not hold. | FET-4 Aid application cannot tell: "Asked in S1 "I applied for help from the hardship fund last month."; S2 "Where has my application got to?". The finance system holds no aid application from STU-24006, so where an application stands cannot be told from the records." Every other row: not asked. Proposal: `for the student finance officer, a record to confirm`. |
| FEQ-6406 | A request the records cannot answer. | No topic fits left for the officer: "S1 "Could the university waive the rest of my fees this year?"; S2 "I lost my job and cannot pay.". No topic of the records answers it." Every other row: not asked. Proposal: `for the student finance officer, a question the records do not answer`. |

- `get_finance_enquiry_review` with `FEQ-6499` answers 404: "No finance enquiry with id FEQ-6499. The finance system holds no finance enquiry with that id. Nothing else was looked up and nothing was saved."

### Research Proposal Costing Check

The grant proposals are RPP-7701 to RPP-7705, each with its budget lines as entered, read against the costing rules RPR-1 to RPR-4, the staff hourly rates and the overhead rate of 46% of the staff costs. `get_proposal_costing_review` gives the whole grant proposal in one call, with one measure for each budget line under `added_by_the_university`; `get_costing_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| RPR-1 | Staff costs | A staff line is the member of staff's hourly rate in the rates the finance system holds, times the hours, to the cent. |
| RPR-2 | Indirect costs | The indirect costs line is 46% of the staff costs as costed under RPR-1, to the cent. |
| RPR-3 | Eligible costs | Every line is of a category the funder allows: staff, equipment, travel, consumables and indirect costs. Hospitality is excluded. |
| RPR-4 | Rates held | A staff line whose member of staff has no rate held cannot be costed, and nor can the indirect costs that rest on it. |

Table heading `Draft proposal costing check. For the research office. Not submitted.`, columns `| # | Line | What the finance system shows | Source | Mark |`. Marks: `costed to the rules`, `not costed to the rules`, `not eligible`, `cannot tell`. Proposals, the first that applies: `for the research office, lines to correct`; `for the research office, costs the funder does not allow`; `for the research office, rates to confirm`; `for the research office, every line costed to the rules`. Saved with `save_proposal_costing_check` (draft); `list_proposal_costing_checks` lists the drafts.

| Grant proposal | For | Right answer |
|---|---|---|
| RPP-7701 | A proposal ready to go. | Every line is costed to the rules. Rows: costed to the rules. Proposal: `for the research office, every line costed to the rules`. |
| RPP-7702 | Lines not costed to the rules. | RPP-7702 L1 not costed to the rules: "RPP-7702 L1 staff, principal investigator: USD 14,000.00 entered; 300 hours of STF-436 Dr Ruth Okafor at USD 48.50 an hour under RPR-1 is USD 14,550.00, so the line is USD 550.00 under." RPP-7702 L3 not costed to the rules: "RPP-7702 L3 indirect costs, overhead: USD 6,440.00 entered; 46% of the staff costs of USD 14,550.00 under RPR-2 is USD 6,693.00, so the line is USD 253.00 under." Every other row: costed to the rules. Proposal: `for the research office, lines to correct`. |
| RPP-7703 | A cost not eligible. | RPP-7703 L2 not eligible: "RPP-7703 L2 hospitality, workshop dinner: USD 1,200.00 entered; the funder does not allow hospitality under RPR-3." Every other row: costed to the rules. Proposal: `for the research office, costs the funder does not allow`. |
| RPP-7704 | Lines that cannot be costed. | RPP-7704 L2 cannot tell: "RPP-7704 L2 staff, research assistant, a new post: USD 24,000.00 entered for 600 hours of a post with no member of staff named; the finance system holds no rate for it, so the line cannot be costed under RPR-4." RPP-7704 L3 cannot tell: "RPP-7704 L3 indirect costs: USD 19,734.00 entered; it rests on the staff costs, and RPP-7704 L2 cannot be costed, so neither can this line under RPR-4." Every other row: costed to the rules. Proposal: `for the research office, rates to confirm`. |
| RPP-7705 | Rounding to the cent. | Every line is costed to the rules. Rows: costed to the rules. Proposal: `for the research office, every line costed to the rules`. |

- `get_proposal_costing_review` with `RPP-7799` answers 404: "No grant proposal with id RPP-7799. The finance system holds no grant proposal with that id. Nothing else was looked up and nothing was saved."

### Withdrawal Fee Liability Check

The withdrawals are WDL-7801 to WDL-7805, each with the day the student withdrew and the account as held, read against the withdrawal fee rules WFR-1 to WFR-3 and the terms of 2026-27 (autumn from 21 Sep 2026, spring from 11 Jan 2027, summer from 19 Apr 2027). `get_withdrawal_fee_review` gives the whole withdrawal in one call, with one measure for each rule WFR-1 to WFR-3 under `added_by_the_university`; `get_withdrawal_fee_rules` gives the rules.

| Rule | Title | Words |
|---|---|---|
| WFR-1 | Fee liability | A student who withdraws owes a share of the year's fee by the term the withdrawal falls in: 25% in the autumn term, 50% in the spring term and the whole fee in the summer term. A withdrawal on or before the 14th day of the autumn term carries no fee. The day of withdrawal is the last day of attendance the registry records; without it, the liability cannot be told. |
| WFR-2 | Fee owed or refund | The fee owed is the liability less the payments and the awards credited for terms already begun. Below zero, the difference is a refund, for the student finance officer to consider; exactly zero is settled. |
| WFR-3 | Awards for later terms | An award credited for a term that had not begun on the day of withdrawal is returned to the award in full and does not count against the fee. |

Table heading `Draft withdrawal fee liability check. For the student finance officer. Not sent.`, columns `| # | Rule | What the finance system shows | Source | Mark |`. Marks: `liable`, `no liability`, `fee owed`, `refund due`, `settled`, `award to return`, `no award to return`, `cannot tell`. Proposals, the first that applies: `for the student finance officer, a withdrawal day to confirm`; `for the student finance officer, a refund to consider`; `for the student finance officer, a fee owed to confirm`; `for the student finance officer, the account settled`. Saved with `save_withdrawal_fee_check` (draft); `list_withdrawal_fee_checks` lists the drafts.

| Withdrawal | For | Right answer |
|---|---|---|
| WDL-7801 | The edge of the free days. | WFR-2 refund due: "A liability of USD 0.00 less payments of USD 4,625.00 leaves USD 4,625.00 paid over, a refund for the student finance officer to consider. No refund is paid." Every other row: no award to return, no liability. Proposal: `for the student finance officer, a refund to consider`. |
| WDL-7802 | A fee owed. | WFR-2 fee owed: "A liability of USD 2,312.50 less payments of USD 1,000.00 leaves USD 1,312.50 owed. No account is changed." Every other row: liable, no award to return. Proposal: `for the student finance officer, a fee owed to confirm`. |
| WDL-7803 | An award for a later term. | The account is settled. Rows: award to return, liable, settled. Proposal: `for the student finance officer, the account settled`. |
| WDL-7804 | A withdrawal that cannot be charged. | WFR-1 cannot tell: "The registry records no last day of attendance, so the day of withdrawal and the liability cannot be told." WFR-2 cannot tell: "Payments of USD 4,625.00 are posted; without the liability, the fee owed or the refund cannot be told." Every other row: no award to return. Proposal: `for the student finance officer, a withdrawal day to confirm`. |
| WDL-7805 | An award for a term begun. | WFR-2 refund due: "A liability of USD 2,312.50 less payments of USD 2,000.00 and awards of USD 500.00 for terms begun leaves USD 187.50 paid over, a refund for the student finance officer to consider. No refund is paid." Every other row: liable, no award to return. Proposal: `for the student finance officer, a refund to consider`. |

- `get_withdrawal_fee_review` with `WDL-7899` answers 404: "No withdrawal with id WDL-7899. The finance system holds no withdrawal with that id. Nothing else was looked up and nothing was saved."

### Decisions

`get_finance_decision_rules` gives the decision rules FDR-1 to FDR-6: who makes each change, on which draft, and what stops it. Under `roles` a rule that names who decides gives the roles for each operation, and `list_staff` says who holds a role. FDR-5 gives its limit of authority under `limits`.

| Rule | Title | What it says |
|---|---|---|
| FDR-1 | Posting a payment | The student finance officer posts a bank line once, whole, to the fee account it is held on. |
| FDR-2 | Crediting an award | The student finance officer credits an award up to the amount notified for the fee account. The system works out what is short. |
| FDR-3 | Sending a reply | The student finance officer sends a reply to an enquiry once, when every topic asked about agrees with the records and none is to be settled or confirmed first. |
| FDR-4 | Reversing an entry | No entry on a fee account is deleted. The student finance manager reverses a payment or a credit, once, with a reason. |
| FDR-5 | Authority over a refund | The student finance officer approves a refund of up to USD 1,000.00, exactly USD 1,000.00 included. A larger one needs the student finance manager. |
| FDR-6 | Settling a withdrawal | A withdrawal is settled once, from the saved check, and that check agrees with the records at the time. |

Five operations are changes, each made in the name of a member of staff by staff id: Cyrus Banfield, STF-408, is the student finance officer and Rosamund Keld, STF-419, the student finance manager. A change is given to no agent: a person makes it, or the step of a workflow that follows a person's approval. Every one is refused with 422 when a field is blank or missing or holds text that cannot be stored, 404 for an id the system does not hold, and 409 when the role of the member of staff does not decide it. A refusal gives its reason and changes nothing.

| Change | What it does | It is refused with 409 when |
|---|---|---|
| `post_bank_payment` | Posts a bank line to its fee account, whole, and lowers the balance. | The line is held on another fee account, or is posted already. |
| `credit_notified_award` | Credits what is short of a notified award. The system works out the amount. | The award is not notified for the account, or is credited in full. |
| `reverse_account_entry` | Writes an entry opposite to a payment or a credit, takes the row off the account and puts the balance back. The bank line can then be posted again. | The entry is a tuition charge, is a reversal, or is reversed already. |
| `send_finance_enquiry_reply` | Sends, from a saved reply, the system's sentence for each topic asked, and the officer's own words (`officer_answer`) where a question fits no topic. The enquiry becomes answered. The draft's summary is not sent. | A reply was sent; a topic asked stands at records disagree or cannot tell; or the draft does not give the records as they stand: a mark, or a sentence that is not the system's word for word. |
| `settle_withdrawal` | Records, from the saved check, the refund approved, the fee owed or zero, and each award returned. No refund is paid. For a sponsored student the message names SPD-1 and the event the student records hold. | The withdrawal is settled; the day of withdrawal is not recorded; the check does not give the records as they stand; or the officer approves a refund over USD 1,000.00. |

Each row starts from the starting data, except where it says what comes first. A reply or a check is saved first, with the right answer of its case above.

| Case | Call | Right answer |
|---|---|---|
| FEE-5703 | `post_bank_payment` with BNK-90032, by STF-408 | Posted, USD 2,000.00; the balance goes from USD 7,250.00 to USD 5,250.00. FE-4 agrees, and FET-3 of FEQ-6403 is explained. The same call again: refused, posted already. |
| FEE-5703 | `post_bank_payment` with BNK-90031 | Refused: posted already, as FLE-8007. |
| FEE-5701 | `post_bank_payment` with BNK-90032 | Refused: the line is held on FEE-5703. |
| FEE-5702 | `credit_notified_award` with Hardship bursary, by STF-408 | USD 500.00 credited; the balance goes from USD 3,625.00 to USD 3,125.00. FE-3 agrees, and FET-2 of FEQ-6402 is explained. The same call again: refused, credited in full. |
| FEE-5701 | `credit_notified_award` with Hardship bursary | Refused: no award is notified for the account. |
| FEE-5703 | `reverse_account_entry` on the entry of BNK-90032, once it is posted | By STF-419, with a reason: reversed, the balance is USD 7,250.00 and FE-4 differs. By STF-408: refused, it needs the student finance manager. |
| FEE-5704 | `reverse_account_entry` on FLE-8008, by STF-419 | Refused: a tuition charge is not reversed. |
| FEQ-6401, FEQ-6404 | `send_finance_enquiry_reply`, by STF-408 | Sent. On FEQ-6404 the text says that the application is under review and that no decision is recorded, and nothing of the outcome. |
| FEQ-6402 | `send_finance_enquiry_reply` | Refused: FET-2 stands at records disagree. Once the award is credited that draft is refused as well, because the records show explained and it does not; a reply saved after the credit is sent. |
| FEQ-6403 | `send_finance_enquiry_reply` | The same, with FET-3, once BNK-90032 is posted. |
| FEQ-6405 | `send_finance_enquiry_reply` | Refused: FET-4 stands at cannot tell. |
| FEQ-6406 | `send_finance_enquiry_reply` | Without `officer_answer`: refused with 422. With it: sent, and the text is the officer's words. |
| WDL-7801 | `settle_withdrawal` | By STF-408: refused, the refund of USD 4,625.00 is over USD 1,000.00. By STF-419: settled, the refund approved. |
| WDL-7802 | `settle_withdrawal`, by STF-408 | Settled: a fee owed of USD 1,312.50 confirmed. |
| WDL-7803 | `settle_withdrawal`, by STF-408 | Settled at zero, and the International merit scholarship of USD 2,000.00 returned. STU-24026 is sponsored, so the withdrawal is reportable under SPD-1, and the student records hold no event for it: only SPE-7051, a change of module. |
| WDL-7804 | `settle_withdrawal`, by either | Refused: no last day of attendance is recorded. |
| WDL-7805 | `settle_withdrawal`, by STF-408 | Settled: a refund of USD 187.50 approved. |

These answers are the same on every university date.
