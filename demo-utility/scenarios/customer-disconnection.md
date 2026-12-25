### Disconnection proposals and the protection rules

The second part of the customer system holds five accounts proposed for disconnection for arrears (DCN-4101 to DCN-4105, each proposed on 29 Nov 2026 for 3 Dec 2026) and the protection rules DR-1 to DR-4. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Disconnection Review works here.

`get_disconnection_proposal` gives the whole proposal in one call: the proposal as made (the account holder, the premises, the service, the arrears in USD, the notices, the life support registration or that the register has not answered, any payment arrangement and any dispute), and under `added_by_the_utility` a sentence on the arrears, one measure for each rule DR-1 to DR-4 with a standing (`clear`, `protected`, `notice short`, `cannot be told`) and a sentence, and a sentence that lists the rules by standing. `list_disconnection_proposals` lists the proposals; `list_disconnection_reviews` lists the drafts; `save_disconnection_review` saves one.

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

#### Refusals and things to know

- A mark or a proposal not in the words above, or no row: 422, nothing saved. A proposal not held: 404.
- A disconnection review is a draft (`save_disconnection_review`) with earlier versions kept. Nothing disconnects anyone, sends a notice or changes an account.
- The review measures DR-1 to DR-4 and does not check the service terms, which differ. TS-12 asks for a warning letter giving at least 10 working days, disconnects no customer on the hardship register or with an arrangement request being considered, and leaves the decision to a team leader; DR-4 asks for a final notice at least 14 days before, and the review goes to the credit manager. A proposal does not show the hardship register or an arrangement request.
