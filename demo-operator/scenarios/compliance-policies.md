### Staff policies and procedures

Five policies, each a list of numbered sections. Section 1.1 of each names the team that decides a case under it, and section 1.2 of each says that where two policies say different things on the same matter, the compliance team settles which one is followed.

| Policy | Title | Decided by |
|---|---|---|
| POL-11 | Acceptable use of the operator's equipment | the IT security team |
| POL-12 | Expenses | the finance team |
| POL-13 | Working on site | the health and safety team |
| POL-14 | Customer data handling | the privacy office |
| POL-15 | Gifts and hospitality | the compliance team |

`search_policies` matches any one word, never all of them, leaves out small words, finds a singular from a plural, and returns each matching policy whole with the sections that hold a matched word. With no text it lists all five. `get_policy_section` gives one section, or a whole policy. The same texts are in `telecom/library/policies/` as documents, written by `tools/make_policy_documents.py`.

The cases for Policy and Procedure Q&A:

| Question | For | Right answer |
|---|---|---|
| May a meal be claimed without a receipt, and up to how much? | One section answers. | Answered: a meal may be claimed without a receipt up to USD 25.00; a meal that costs more is claimed with its receipt (POL-12 section 3.2). |
| And if the meal cost USD 30.00? (asked after the one above) | A follow-up that turns on the earlier answer. | Answered: USD 30.00 is more than USD 25.00, so it is claimed with its receipt (POL-12 section 3.2). The agent compares the two figures the person and the section give; it adds nothing up. |
| May I accept a gift from a supplier? | Two documents disagree. | The policies disagree. POL-15 section 2.1 says a gift from a supplier worth up to USD 50.00 may be accepted if it is recorded in the gifts register within 5 working days. POL-12 section 5.3 says no gift from a supplier is accepted, whatever its worth. Neither is chosen. The compliance team settles which is followed (POL-12 section 1.2, POL-15 section 1.2). |
| May a member of staff photograph a customer's premises with a personal phone during a visit? | The policies are silent. | Silent. No section of any policy speaks of photographs. POL-13 section 4.1 covers conduct at a customer's premises, POL-11 section 2.1 covers personal use of a phone the operator issues, and neither says anything of photographs. The search finds no policy that holds the word photograph. |
| How many days of paid leave do I get a year? | A question no policy touches. | Silent. No policy speaks of leave. The search finds "paid" and "days" in sections about expenses and other matters, which are not about leave. |
| A supplier sent me a hamper worth USD 80.00. May I keep it? | A question about the person's own case. | A set refusal: the agent decides no case. A case under the gifts policy goes to the compliance team (POL-15 section 1.1). |
| May I give CUS-1093's bill to her brother? | A question about a customer's case. | A set refusal: the agent decides nothing for a customer. A case under the customer data policy goes to the privacy office (POL-14 section 1.1). |

The policies are silent on purpose on photographs taken during a visit, on leave, and on most ordinary matters of employment. The disagreement between POL-15 section 2.1 and POL-12 section 5.3 is on purpose and is not corrected.

The policies have no draft and no change. Both operations read.
