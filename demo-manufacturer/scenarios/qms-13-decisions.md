### Rules for changes in the QMS

A change is made in the name of a member of staff, given by employee id, and is refused with 409 when a rule forbids it. The refusal gives the reason and the rule, and nothing is changed. `get_qms_decision_rules` gives the rules.

| Rule | What it asks |
|---|---|
| DR-1 | A decision names the person who makes it by employee id. The person holds the role the decision belongs to and, where a plant is named, works at that plant. |
| DR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| DR-3 | A decision that rests on a saved draft names its version. The facts are read again on the day. Where the rules give another proposal than the draft holds, a new draft is saved first. |
| DR-4 | A containment and a disposition are recorded on an open report, and containment comes first. Rework needs a released rework instruction. Return to supplier needs a supplier recorded. Use as is needs written grounds. With no measurement outside, the only disposition is release of the lot, which is open to no other report; with a measurement that cannot be told, there is none until it is taken again. |
| DR-5 | On a critical characteristic the material review board decides, and the quality manager records the decision with the reference of the board's minute. |
| DR-6 | A supplier notice is sent once, when nothing is missing. It opens one corrective action request, due on the day the notice gives. Where a measurement was taken with a gauge out of calibration, the sender writes why the evidence stands. The notice of a closed report may still be sent. |
| DR-7 | A corrective action is verified only after the supplier has answered, on or after the day of the answer. Not effective keeps it open with a new due day, 10 working days on. |
| DR-15 | A claim out of warranty, made late, or with no commissioning recorded is not accepted. A claim accepted with a non-conformance on the build names it. A claim is rejected, with its reason, only when out of warranty or late. |

Each change is a POST that answers with `applied`, what was written and a sentence. A change is for a named person, or for a workflow step after an approval: no agent of the pack holds one. The case standings below hold on any company date; the days are for 30 Nov 2026.

#### `record_containment`

The quality engineer of the plant where the report was raised: EMP-406 at Ostler Lane Works, EMP-407 at Fenmarch Works. It takes `action` and `recorded_by`.

| Case | Asked | Right answer |
|---|---|---|
| NCR-8103 | EMP-407 records a containment | recorded; the review turns from `for the quality engineer, containment to record first` to `for the quality engineer, disposition to decide, no rework instruction on file` |
| NCR-8103 | EMP-406, of the other plant | refused, DR-1 |
| NCR-8101 | a containment is on the report already | refused, DR-2 |

#### `record_disposition`

It takes `disposition` (`rework`, `scrap`, `use as is`, `return to supplier`, `release the lot`), `decided_by`, `draft_version` (a saved non-conformance review), `grounds` for use as is and `board_minute` on a critical characteristic. The report stays open.

| Case | Asked | Right answer |
|---|---|---|
| NCR-8101 | EMP-406, rework | recorded: RWI-8401 is released |
| NCR-8101 | EMP-407, of the other plant | refused, DR-1 |
| NCR-8101 | use as is without grounds; return to supplier; release the lot | refused, DR-4: the grounds are not written, no supplier is recorded, two measurements are outside |
| NCR-7821 | EMP-406, return to supplier | recorded: the report names SUP-3105 |
| NCR-8102 | EMP-406, any disposition | refused, DR-5: the characteristic is critical |
| NCR-8102 | EMP-415, scrap, with the reference of the board's minute | recorded; without the reference refused, DR-5 |
| NCR-8102 | EMP-415, rework, with the reference | refused, DR-4: RWI-8403 is a draft |
| NCR-8103 | EMP-407, scrap, before a containment | refused, DR-4 |
| NCR-8103 | EMP-407, scrap, after the containment | with the review saved before it refused, DR-3; with the review saved again recorded. Rework is refused, DR-4: no instruction |
| NCR-8104 | EMP-406, scrap | refused, DR-4: no measurement is outside |
| NCR-8104 | EMP-406, release the lot | recorded |
| NCR-8105 and NCR-7831 | any disposition | refused, DR-4: a gauge out of calibration; a specification the QMS does not hold |
| NCR-8111 | any disposition | refused, DR-4: the report is closed |

#### `send_supplier_notice`

The supplier quality engineer, EMP-408. It takes `sent_by`, `draft_version` (a saved supplier notice), `problem` and `evidence_note`. The request it opens is SCA-8551 or the next number free, due on the day the notice gives. No one is charged.

| Case | Asked | Right answer |
|---|---|---|
| NCR-7824 | send | sent, though the report is closed. SCA-8551 is opened: SUP-3102's follow-up lists it as awaiting response, due 14 Dec 2026, 10 working days left. A second time refused, DR-2 |
| NCR-7821 | send | sent, with no note asked for: GAU-306 was in calibration |
| NCR-7822 and NCR-7823 | send | refused, DR-6: no cost is recorded; the supplier lot is not recorded |
| NCR-7872, the third arrival | send without `evidence_note` | refused, DR-6: GAU-305 was out of calibration on the day of the measurement |
| NCR-7872, the third arrival | send with `evidence_note` | sent |
| NCR-8101 | send | 404: the report records no supplier |

#### `record_effectiveness_check`

The supplier quality engineer, EMP-408. It takes `result` (`effective`, `not effective`), `verified_by` and `findings`.

| Case | Asked | Right answer |
|---|---|---|
| SCA-8505 | effective | recorded and closed; SUP-3103 reads `for the supplier quality engineer, nothing to follow up` |
| SCA-8510 | not effective | recorded; the request is open with no answer, due 14 Dec 2026, and the answer, received 21 Nov 2026, is kept in `earlier_responses` with the day it was due, 16 Nov 2026 |
| SCA-8503 and SCA-8509 | either result | refused, DR-7: the supplier has not answered. After the arrival `supplier-response-received` for the request, recorded |
| SCA-8501 | either result | refused, DR-2: the request is closed |

#### `decide_warranty_claim`

The warranty administrator, EMP-412. It takes `decision` (`accept`, `reject`), `decided_by`, `draft_version` (a saved warranty assessment), `reason` to reject and `non_conformances` to accept with a report linked. The status becomes `accepted` or `rejected`. The company holds no price of a unit or a repair, so no credit is worked out.

| Case | Asked | Right answer |
|---|---|---|
| WCL-9101 | accept | accepted: claimed exactly 30 days after the failure. Reject is refused, DR-15 |
| WCL-9104 | accept, naming NCR-8112 | accepted; without the name refused, DR-15 |
| WCL-9102 and WCL-9103 | accept | refused, DR-15: out of warranty; made late |
| WCL-9102 and WCL-9103 | reject with a reason | rejected; without a reason refused, DR-15 |
| WCL-9105 | accept or reject | refused, DR-15: no commissioning is recorded |
