### Disconnection proposals and the protection rules

The second part of the customer system holds five accounts proposed for disconnection for arrears (DCN-4101 to DCN-4105, each proposed on 29 Nov 2026 for 3 Dec 2026) and the protection rules DR-1 to DR-4. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Disconnection Review works here.

`get_disconnection_proposal` gives the whole proposal in one call: the proposal as made (the account holder, the premises, the service, the arrears in USD, the notices, the life support registration or that the register has not answered, any payment arrangement and any dispute), and under `added_by_the_utility` a sentence on the arrears, one measure for each rule DR-1 to DR-4 with a standing (`clear`, `protected`, `notice short`, `cannot be told`) and a sentence, and a sentence that lists the rules by standing. `list_disconnection_proposals` lists the proposals; `list_disconnection_reviews` lists the drafts; `save_disconnection_review` saves one; `decide_disconnection_proposal` records the credit manager's decision, a change that is given to no agent.

#### The rules

| Rule | What protects or falls short | Standing |
|---|---|---|
| DR-1 | A premises registered for life support. A register that has not answered. | protected; cannot be told |
| DR-2 | A payment arrangement with no instalment missed. A broken arrangement protects nothing. | protected |
| DR-3 | An open dispute on the arrears. A closed dispute protects nothing. | protected |
| DR-4 | A reminder and a final notice, the final notice at least 14 days before the proposed date, the days counted by the system. | notice short |

#### Disconnection Review

Table heading `Draft disconnection review. For the credit manager. Not issued.`, columns `| # | Protection | What the records show | Source | Mark |`. Proposals, in this order of precedence: `for the credit manager, a protected customer`; `for the credit manager, a record to settle first`; `for the credit manager, the notice falls short`; `for the credit manager, no protection found`.

| Proposal | For | What is in the records | Right answer |
|---|---|---|---|
| DCN-4101 | No protection. | Harlan Petch, 44 Tanner Row, Marlow Reach, electricity, USD 412.60. Reminder 21 Oct 2026, final notice 5 Nov 2026 (28 days before). Arrangement agreed 1 Sep 2026, 2 of 4 instalments missed. | Clear: DR-1, DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: none. The broken arrangement protects nothing. Proposal: no protection found. |
| DCN-4102 | Life support. | Wenna Coyle, 12 Ferry Lane, Port Ilvane, electricity, USD 288.15. Registered for life support. Final notice 9 Nov 2026 (24 days before). | Clear: DR-2, DR-3 and DR-4. Protected: DR-1. Notice short: none. Cannot be told: none. Proposal: a protected customer. |
| DCN-4103 | A dispute. | Olan Breck, 7 Lockgate, Marlow Reach, electricity, USD 530.00. A dispute open since 21 Nov 2026 on an estimated bill. | Clear: DR-1, DR-2 and DR-4. Protected: DR-3. Notice short: none. Cannot be told: none. Proposal: a protected customer. |
| DCN-4104 | A notice too late. | Petra Lusk, 19 Orchard Gate, Tallowby, water, USD 176.40. Reminder 31 Oct 2026, final notice 22 Nov 2026. | Clear: DR-1, DR-2 and DR-3. Protected: none. Notice short: DR-4. Cannot be told: none. "The reminder went on 31 Oct 2026 and the final notice on 22 Nov 2026, 11 days before the proposed date of 3 Dec 2026; DR-4 asks for at least 14 days." Proposal: the notice falls short. |
| DCN-4105 | The register has not answered. | Ansel Moye, 5 Beacon Hill, Port Ilvane, electricity, USD 342.75. | Clear: DR-2, DR-3 and DR-4. Protected: none. Notice short: none. Cannot be told: DR-1. Proposal: a record to settle first. |
| DCN-4199 | A proposal the system does not hold. | - | 404: "No disconnection proposal with id DCN-4199. The customer system holds no disconnection proposal with that id. Nothing else was looked up and nothing was saved." |

#### The decision on a proposal

`decide_disconnection_proposal` records what the credit manager, Maren Tolvey (STF-213), decides: `approve`, `give a later date` or `withdraw` (AU-5). It is a change, made in the name of a member of staff. The status becomes `approved`, `given a later date` or `withdrawn`, and the read of the proposal gives the decision, a sentence on it, and DR-4 measured to the date decided. A decision is made once (AU-10): giving a later date is the decision, and no second one follows it. It cuts no supply off.

To approve or to give a later date, every rule must be clear, measured as the read measures it; a refusal gives the rule and the system's sentence. A later date is after the proposed date, keeps DR-4 and is a working day of Meridia. The proposed date itself is not tested for a working day. A proposal may be withdrawn whatever the rules say. A later date and a withdrawal need reasons.

| Proposal | Asked | Right answer |
|---|---|---|
| DCN-4101 | approve | Approved for 3 Dec 2026. Any decision after it: 409, already decided. |
| DCN-4102 | approve, or a later date | 409: DR-1 protects the household. Withdraw: allowed. |
| DCN-4103 | approve, or a later date | 409: DR-3 protects the household. Withdraw: allowed. |
| DCN-4104 | approve | 409: DR-4, the final notice is 11 days before. "The first working day after the proposed date that keeps DR-4 is 7 Dec 2026." |
| DCN-4104 | a later date of 5 Dec 2026 | 409: 13 days after the final notice. |
| DCN-4104 | a later date of 6 Dec 2026 | 409: 14 days after the final notice is enough for DR-4, and the day is not a working day. |
| DCN-4104 | a later date of 7 Dec 2026 | Given: 15 days after the final notice, and DR-4 is then clear. |
| DCN-4105 | approve, or a later date | 409: DR-1 cannot be told until the life support register answers. |
| DCN-4105 after the arrival `register-answer` | approve | Approved for 3 Dec 2026: the premises is not registered, and every rule is clear. |

These answers hold on every utility date, apart from which later date of DCN-4104 is a working day. The final notice always went 8 days before the utility date, so 14 days after it is 6 days after the utility date: where that day is a working day it may be given, and where it is not, the next working day is the earliest.

The arrival `register-answer` brings the life support register's answer for DCN-4105: 5 Beacon Hill, Port Ilvane is not registered. The proposal keeps each answer under `register_answers` with its time. Sent again, the register gives the same answer.

| Refusal of the decision | Status |
|---|---|
| The proposal or the staff id is not held | 404 |
| No decision or a word not in the three; a blank staff id; no reasons for a later date or a withdrawal; no new date for a later date; a new date that is not a date in the form YYYY-MM-DD, is more than 365 days after the utility date or comes with another decision | 422 |
| Not the credit manager; already decided; no saved review with the version given; a new date not after the proposed date; a rule that is not clear; a new date that is not a working day | 409 |

#### Refusals and things to know

- A mark or a proposal not in the words above, a rule that is not DR-1 to DR-4, or no row: 422, nothing saved. A proposal not held: 404.
- A disconnection review is a draft (`save_disconnection_review`) with earlier versions kept. No operation disconnects anyone, sends a notice or changes an account.
- The review measures DR-1 to DR-4 and does not check the service terms, which differ. TS-12 asks for a warning letter giving at least 10 working days, disconnects no customer on the hardship register or with an arrangement request being considered, and leaves the decision to a team leader; DR-4 asks for a final notice at least 14 days before, and the review goes to the credit manager, who decides (AU-5). A proposal does not show the hardship register or an arrangement request.
