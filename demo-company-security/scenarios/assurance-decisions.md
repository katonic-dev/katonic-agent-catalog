### Who decides in the security assurance system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_assurance_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1, nobody decides on their own request, stands for every change and is on the page of access security.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-61 | The answers to a customer's questionnaire: The security assurance lead releases the answers to a customer's security questionnaire. | security assurance lead: Thurstan Edyvean (EMP-3710) |
| SE-AU-62 | The security evidence of a supplier: The security assurance lead accepts the security evidence of a supplier or sends it back. (SEPC-9) | security assurance lead: Thurstan Edyvean (EMP-3710) |

#### The changes in the security assurance system

None of them is given to an agent. A refusal answers 404 or 409 with its reason, ends with the closing sentence of the operation and changes nothing. A body out of form answers 422. Each change is made once on a record, and `POST /admin/reset/assurance` gives the start back. Both rest on picks a model made: `picks` carries the same picks as were sent to the review read, the system measures them again, and each row of the saved draft is compared with what they give. Each row on a pick that names an approved answer, a service or a control area names it. A draft with such a row that names something else, or does not name it, is refused, also where its marks are the same. A row on a pick of none is held to its mark alone. The records below are held for these changes, and no agent's case rests on them. The cases stand on every company date; the dates written here are those of 2026-11-30.

| Operation | What it does | Closing sentence of a refusal |
|---|---|---|
| `release_questionnaire_answers` (change) | Records the approved answer of each of the four areas as released to the customer, word for word from the records, with its source. No message is sent. | Nothing was released. |
| `sign_off_supplier_evidence` (change) | Accepts an evidence set for the year, or sends it back with the follow-up questions of SE-SE-6. No message is sent. | Nothing was recorded. |

#### Release the answers to a questionnaire

Thurstan Edyvean (EMP-3710) releases them, and reads each answer against its question first: the system checks that an answer is approved and its source current, not that it answers what is asked. `get_questionnaire_question` and `get_questionnaire_review` show the decision.

| Case | What is in the records | Who and what | Right answer |
|---|---|---|---|
| SEQN-404 | From Larkfield Stores. The picks are SEAN-102, SEAN-111, SEAN-121 and SEAN-131, every source current. | EMP-3710 | Released: the four approved answers are on the decision with their sources. A second release is refused. |
| SEQN-404 | The same. | EMP-3700 | 409: "By SE-AU-61 it is held by the security assurance lead, Thurstan Edyvean (EMP-3710)." |
| SEQN-405 | From Mossdale Clinics. The certification answer is SEAN-132, which rests on SECT-2, valid to 20 Nov 2026. | EMP-3710 | 409: "SE-QQ-4, source out of date". The sentence of the review is quoted whole. |

#### Accept a supplier's evidence or send it back

Thurstan Edyvean (EMP-3710) decides. Evidence with a period out of date, a gap, a scope exclusion or an exception is accepted only with a reason, and its questions stay on the decision as left open. Evidence with no question to ask is not sent back. What the supplier sends next is held as another evidence set. `get_supplier_evidence_question` and `get_supplier_evidence_review` show the decision.

| Case | What is in the records | Who and what | Right answer |
|---|---|---|---|
| SESE-9705 | From Harrowby Translation. The report's period ended and the test was made exactly 365 days before, and the certificate is valid to the company date: every period is current. | EMP-3710, accept | Accepted. Sending it back is refused: "SESE-9705 has nothing to send back (SE-SE-6)." |
| SESE-9705 | The same. | EMP-3018, accept | 409: "By SE-AU-62 it is held by the security assurance lead, Thurstan Edyvean (EMP-3710)." |
| SESE-9706 | From Selwick Archiving. No certificate is held, and one high finding of the test is open. | EMP-3710, accept with no reason | 409: "SE-SE-2, gap: No security certificate is held for the supplier." With a reason it is accepted, with two questions left open. |
| SESE-9706 | The same. | EMP-3710, send back | Sent back with two questions: "Please send a current security certificate." and "Please say when the 1 open high finding of the test of 1 Oct 2026 will be closed." |
