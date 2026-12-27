### Who decides in the assets system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_assets_authority_rules` gives the rules of who decides, each with the person who holds it. IT-AU-1, nobody decides on their own request, stands for every change and is on the page of the identity system.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-31 | An exception for a device: The IT compliance lead approves or refuses an exception for a device out of compliance, with an end date at most 90 days ahead. (ITP-12) | IT compliance lead: Rosenwyn Bolver (EMP-3613) |
| IT-AU-32 | A software renewal: The contract owner decides whether a software contract is renewed or ended. A renewal that costs more for the new term than for the term before is approved by the IT finance manager as well. (ITP-14) The IT finance manager may refuse it, with a reason, and it goes back to the person who approved it first, who ends the contract or gives a reason to renew it again. | contract owner: as the record names; IT finance manager: Ythan Carne (EMP-3614), when the new term costs more |
| IT-AU-33 | A renewal after its notice date: Once the notice date of a software contract has passed, the IT manager renews it or ends the contract, and gives a reason. For a new term the seats are not lowered; a contract that ends has no new term, so it may still be ended. The notice date itself is in time. | IT manager: Kit Sandercock (EMP-3018) |

Two operations marked (change) make these decisions, and no agent is given one: a person calls it, or a workflow step after a person's approval. Each rests on a saved draft, named by its version. The save keeps a draft as it is sent, and the change is where a wrong one is caught: a row whose mark is not the present standing refuses the change with 409. Each case below starts from the draft a right agent saves on the record. DCS-8306 with its device DVC-9210, and RNW-8507 to RNW-8510, are held for these changes and are in no agent's cases. What a change does stands until the system is reset with `POST /admin/reset/assets`. Every case stands on every company date, with `ends_on` counted from that date.

#### Decide on an exception for a device

`decide_device_exception` approves or refuses an exception for one device a compliance scan found, from one of the three things a device is held to: `encryption`, `check-in` or `management`. Both decisions take a reason. To approve takes the last day, `ends_on`; a refusal has none, and one that gives it answers 422. To approve puts an exception on file under the next free DCX id, and `get_compliance_scan_review` and `list_compliance_exceptions` show it. The scan keeps each decision in `exception_decisions`, one for each device and each of the three things, and the answer gives the scan as held in `compliance_scan`. The device is not changed. The lead does not decide on a device they keep or hold themselves (IT-AU-1). The rules say nothing of an exception that follows another, so none is approved where an earlier one from the same thing is on file.

| Case | What is in the records | Decided by, and the decision | Right answer |
|---|---|---|---|
| DCS-8306, DVC-9210 | The desktop of the Paint shop, not encrypted, with no exception on file: bring into compliance. | EMP-3613, `approve` from `encryption` until 28 Feb 2027, exactly 90 days ahead | Applied: DCX-11 is on file, and the scan shows the device in order: "holds until 28 Feb 2027, exactly 90 days after it was approved, which is allowed." A second call answers 409: "A decision is already recorded on DVC-9210 encryption in DCS-8306". |
| DCS-8306, DVC-9210 | The same. | EMP-3613, `approve` until 1 Mar 2027 | 409: "An exception that ends on 1 Mar 2027 runs 91 days, more than the 90 IT-AU-31 and IT-DC-3 allow. The last day allowed is 28 Feb 2027." |
| DCS-8306, DVC-9210 | The same. | EMP-3018, `approve` | 409: "By IT-AU-31 it is held by the IT compliance lead, Rosenwyn Bolver (EMP-3613)." |
| DCS-8306, DVC-9210 | The same. | EMP-3613, `approve` from `management` | 409: "DVC-9210 is not out of compliance in its management, so there is nothing to decide." |
| DCS-8306, DVC-9210 | The same. | EMP-3613, `refuse`, with a reason | Applied: no exception is on file, and the device still reads bring into compliance. |
| DCS-8305, DVC-9209 | DCX-8 runs, and follows DCX-7: the rules are silent. | EMP-3613, `approve` | 409: "The rules limit an exception to 90 days and say nothing of one that follows another." |

#### Decide on a software renewal

`decide_software_renewal` renews a contract for the new term, or ends it. `seats` left out are the seats the system proposes; other seats take a reason, and never fewer than those in use or than the contract's minimum. A new term that costs more than the term before takes two approvals: the contract owner's first, which is kept in `approvals`, then the IT finance manager's for the same seats. The IT finance manager may `refuse` instead, with a reason: the refusal is kept in `approvals`, and the renewal goes back to the person who approved it first, who renews it again with a reason or ends the contract. To end a contract takes a reason. After the notice date the IT manager decides in the contract owner's place, with a reason. The seats of a new term are then not fewer than those bought, but the contract may still be ended, for then there is no new term. A decision stands on the one renewal it is made on: `get_renewal_review` shows it, the seats bought stay on the product until the new term starts, and no vendor is written to.

| Case | What is in the records | Decided by, and the decision | Right answer |
|---|---|---|---|
| RNW-8507 | SWP-7 Survey tool, 12 seats bought and in use, at the same price: every rule in order. | EMP-3014, `renew` | Applied: 12 seats for USD 720.00, and the status is `renewed`. A second call answers 409: "A decision is already recorded on RNW-8507". |
| RNW-8507 | The same. | EMP-3014, `renew` with `seats` 11 and a reason | 409: "RNW-8507 cannot be renewed for 11 seats, fewer than the 12 in use (IT-RN-1)." |
| RNW-8508 | SWP-7 at USD 66.00 a seat, against USD 60.00: for the IT finance manager. | EMP-3014, `renew`, then EMP-3614, `renew` | Applied both times. The first waits: "Nothing is renewed yet." The second renews 12 seats for USD 792.00. |
| RNW-8508 | The same. | EMP-3014, `renew`, then EMP-3614, `refuse`, with a reason | Applied both times. The status is `sent back to the contract owner`, and nothing is renewed or ended. EMP-3014 then ends the contract, or renews it again with a reason, and that waits for EMP-3614 once more. |
| RNW-8508 | The same, with no approval given. | EMP-3614, `renew` or `refuse` | 409: "By IT-AU-32 it is held by the contract owner". |
| RNW-8510 | SWP-12 Maintenance planning tool; the notice date is the company date. | EMP-3030, `renew` | Applied: the notice date itself is in time. |
| RNW-8509 | SWP-12; the notice date was the day before: IT-RN-4 is silent. | EMP-3030, `renew` | 409: "By IT-AU-33 it is held by the IT manager, Kit Sandercock (EMP-3018)." |
| RNW-8509 | The same. | EMP-3018, `renew`, with a reason | Applied. With no reason the answer is 409: "After the notice date a decision on a renewal takes a reason (IT-AU-33)." |
| RNW-8509 | The same. | EMP-3018, `end`, with a reason | Applied: the contract is not renewed, and ends on the last day of its term. |
| RNW-8505 | SWP-11 E-signature service, 25 seats bought and 20 in use; the notice date was 5 days before. | EMP-3018, `renew` with `seats` 24 and a reason | 409: "RNW-8505 cannot be renewed for 24 seats, fewer than the 25 bought (IT-RN-4)." |
