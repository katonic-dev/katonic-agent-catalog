### Who decides in the exposure management system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_exposure_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1, nobody decides on their own request, stands for every change and is on the page of access security. The review memo on an exception goes to the head of information security in every case. The vulnerability management lead decides on the exception, and for a critical system the head of information security approves it as well.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-21 | A security exception: The vulnerability management lead approves or refuses an exception to a security standard. How long it may last is set by SE-EX-3. (SEPC-5, SEPY-4) | vulnerability management lead: Ewart Trounson (EMP-3708) |
| SE-AU-22 | A security exception for a critical system: For a critical system, the head of information security approves or refuses the exception as well. It is granted when both have approved it. (SEPC-5, SEPY-4) | head of information security: Isaura Penhaligon (EMP-3700) |
| SE-AU-23 | The result of a retest: The vulnerability management lead records the result of a retest of a penetration test finding. | vulnerability management lead: Ewart Trounson (EMP-3708) |
| SE-AU-24 | A fix shortlist: The vulnerability management lead accepts the fix shortlist of a scan run. | vulnerability management lead: Ewart Trounson (EMP-3708) |

#### The changes in the exposure management system

None of them is given to an agent. A refusal answers 404 or 409 with its reason, ends with the closing sentence of the operation and changes nothing. A body out of form answers 422. Each change is made once on a record, and `POST /admin/reset/exposure` gives the start back. The records below are held for these changes, and no agent's case rests on them. The cases stand on every company date; the dates written here are those of 2026-11-30.

| Operation | What it does | Closing sentence of a refusal |
|---|---|---|
| `decide_exception_request` (change) | Approves or refuses one exception request, on a saved exception review memo. When every approval needed is given, the exception is granted to the expiry date the review proposes. | Nothing was granted. |
| `accept_fix_shortlist` (change) | Accepts one saved fix shortlist of a scan run and makes the accepted shortlist, from SESL-5991. The company date is the day of acceptance. | Nothing was accepted. |
| `record_retest_result` (change) | Records the day and the result of the retest of a penetration test finding: passed closes the finding, failed reopens it. | Nothing was recorded. |

#### Decide an exception request

Ewart Trounson (EMP-3708) decides. On an asset of critical criticality Isaura Penhaligon (EMP-3700) approves as well, in either order, and one refusal is enough. A refusal needs a reason. The memo named by `draft_version` is compared with the review again, rule by rule. `get_exception_request_review` shows the approvals and the decision. The finding stays open: the fix ranking and the remediation requests do not read exceptions.

| Case | What is in the records | Who and what | Right answer |
|---|---|---|---|
| SEXR-9405 | SEF-5231 (severity score 4.3) on SEAS-12, of low criticality; 90 days asked, exactly the limit; every rule met. | EMP-3708, approve | Granted to 27 Feb 2027. A second decision is refused: "A decision is already recorded on SEXR-9405". |
| SEXR-9405 | The same. | EMP-3701 or EMP-3700, approve | 409: "By SE-AU-21 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708)." |
| SEXR-9406 | SEF-5212 (severity score 8.8) on SEAS-4; 91 days asked, one over the limit. | EMP-3708 or EMP-3700, approve | 409: "SE-EX-3 is not met: The request asks for 28 Feb 2027, 91 days from the request, but a severity score of 8.8 allows at most 90 days from the request, to 27 Feb 2027." Refusing it with a reason is recorded. |
| SEXR-9407 | SEF-5205 (severity score 3.7) on SEAS-1, of critical criticality; 60 days asked; every rule met. | EMP-3708, approve; then EMP-3700, refuse | The approval is recorded and nothing is granted. The refusal answers 422 with no reason. With one, the request is refused and the approval stays on record. |
| SEXR-9408 | SEF-5212 on SEAS-4, of critical criticality; 90 days asked, exactly the limit; every rule met. | EMP-3708, approve; then EMP-3708 again; then EMP-3700, approve | The first waits for the head of information security. The second is refused: "each approval is given by another person". The third grants the exception to 27 Feb 2027. |

#### Accept a fix shortlist

Ewart Trounson (EMP-3708) accepts. `save_fix_shortlist` takes the marks as they are sent, so a wrong rank is caught here and not at the save. A scan run has one accepted shortlist: SESR-5101 to SESR-5104 have theirs, SESL-5301 to SESL-5304.

| Case | What is in the records | Who and what | Right answer |
|---|---|---|---|
| SESR-5105 | SEF-5211 fix next (severity score exactly 9.0), SEF-5222 no fix published, SEF-5212 and SEF-5213 fix in cycle; a saved shortlist with those ranks. | EMP-3708 | SESL-5991 is made. `get_accepted_shortlist_requests` gives three requests, with SEF-5211 due 14 Dec 2026. |
| SESR-5105 | A saved shortlist that marks SEF-5212 fix first. | EMP-3708 | 409, which quotes the ranking: SEF-5212 is fix in cycle, for its score of 8.8 is below 9.0. |
| SESR-5105 | A saved shortlist with the right ranks. | EMP-3700 | 409: "By SE-AU-24 it is held by the vulnerability management lead, Ewart Trounson (EMP-3708)." |

#### Record the result of a retest

Ewart Trounson (EMP-3708) records it. The day of the retest lies from the day the fix ticket closed to the company date, both days counting. A failed retest needs a reason that says what was still found. The fix ticket is unchanged. The cases are the findings of SEPT-904, the test of the service planning app.

| Case | What is in the records | Who and what | Right answer |
|---|---|---|---|
| SEPF-9401 | Fix ticket SEPK-531 closed 26 Nov 2026, due on the company date: ready for retest. | EMP-3708, passed | `get_test_report_findings` marks it closed. |
| SEPF-9401 | The same. | EMP-3708, failed, with a reason | `get_test_report_findings` marks it retest failed. With no reason, 422. |
| SEPF-9401 | The same. | EMP-3708, a retest of 25 Nov 2026 | 409: "The retest of 25 Nov 2026 is before the fix ticket SEPK-531 closed, on 26 Nov 2026". |
| SEPF-9402 | Fix ticket SEPK-532 in progress. | EMP-3708, passed | 409: "SEPF-9402 is not ready for retest (SE-PT-4)." |
| SEPF-9403 | On something that is not in the asset register, with no fix ticket. | EMP-3708, passed | 409: "SEPF-9403 is not ready for retest (SE-PT-1)." |
