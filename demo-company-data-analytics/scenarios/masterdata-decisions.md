### Who decides in the master data hub system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_masterdata_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-51 | A match pair: The steward of the master data entity merges a pair of records or keeps it apart. An unclear pair, or a decision against the proposal, needs a reason. (DT-MM-4) | steward of the entity: as the record names |
| DT-AU-52 | A new version of a code list: The owner of a code list takes or holds its new version, and says what each retired code in use becomes. (DT-CL-4) | reference data owner: as the record names |

#### Merging or keeping a pair of records

`decide_match_pair` is a change and is given to no agent. The steward of the entity merges a pair or keeps it apart, resting on a saved match proposal. The survivor of a merge gets its empty fields from the other record, which is marked `merged_into` and not deleted, and each open pair of the same review that named it names the survivor. The decision is in `pair_decisions` of the review.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTMB-304 is a review of customer records that no agent's case reads: DTMP-8 (DTMR-15 and DTMR-16), DTMP-9 (DTMR-16 and DTMR-17) and DTMP-10 (DTMR-18 and DTMR-19). DTMP-8 and DTMP-9 share a record.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMP-8 of DTMB-304 | A merge on the limit. | The pair scores exactly 80, a merge is proposed, and DTMR-15 has no phone. | EMP-3732 merges with survivor DTMR-15 and needs no reason: DTMR-16 is merged into DTMR-15, "Phone of DTMR-15 is filled from it. DTMP-9 now names DTMR-15 in its place." The decision keeps the score of 80. |
| DTMP-8 of DTMB-304 | The wrong person. | The same. | EMP-3737 is refused: "By DT-AU-51 it is held by the steward of the entity, Arthek Bosustow (EMP-3732)." |
| DTMP-9 of DTMB-304 | An unclear pair, moved by the first merge. | After DTMP-8 is merged, the pair is DTMR-15 and DTMR-17, and it still scores 60. | EMP-3732 merges with survivor DTMR-15 and gives no reason: refused, "To merge a pair marked unclear needs a reason (DT-MM-3, DT-AU-51)." With a reason it is merged. DTMR-16 as the survivor is refused, for the pair names DTMR-15 in its place. |
| DTMP-10 of DTMB-304 | A decision against the proposal. | The pair scores 10, and a keep is proposed. | EMP-3732 merges and gives no reason: refused, "To merge a pair marked keep proposed needs a reason (DT-MM-3, DT-AU-51)." A keep needs none: "DTMR-18 and DTMR-19 are kept apart." With the last pair decided the review's status is decided. |

- A record merged on one review closes the pairs of other reviews that name it. A merge of DTMP-1 on DTMB-301 with survivor DTMR-1 leaves nothing to decide on the same pair of an arrived review: "DTMR-2 was merged into DTMR-1 on 30 Nov 2026, so DTMP-1-901 holds nothing to decide." A review whose last open pair is closed this way is decided.
- A merge of a pair the agent's cases read changes what they read. `POST /admin/reset/masterdata` puts the system back.

#### Taking or holding a new version of a code list

`decide_code_list_version` is a change and is given to no agent. The owner of a code list takes or holds its new version, resting on a saved code list change list, and says in `replacements` what each retired code in use becomes. The decision is on the review and, as `new_version_decision`, on the list. The version in use stays in use, and no table changes: loading the new version is not done here.

Two code lists have a review that no agent's case reads. DTCL-4, Contact topic codes, has review DTRL-604, the internal codes DTIC-14 to DTIC-16 and the use DTCU-8, the topic of the support cases in DTT-24. DTCL-5, Region codes, has review DTRL-605 and the internal codes DTIC-17 to DTIC-20, which no use holds.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTRL-604 | A retired code in use. | v3 of DTCL-4 retires OT Other, which 310 rows of DTT-24 hold, and adds GQ General question. | EMP-3737 takes it with no replacement: refused, "What OT becomes is decided before v3 is taken (DT-CL-4)." With OT to OT: refused, "OT is not a code of v3, so OT cannot become it." With OT to GQ: taken, and "v2 stays in use until v3 is loaded". |
| DTRL-605 | A version that only adds. | v2 of DTCL-5 adds C Central and retires nothing. | EMP-3732 takes it with no replacement. EMP-3737 is refused: "By DT-AU-52 it is held by the reference data owner, Arthek Bosustow (EMP-3732)." |

- To hold a version needs a reason, and without one the request answers 422. A version held may be decided again on a later review of the list. A version taken may not: the status of every other open review of the list is then decided, and the message of the change names it. A review that arrives later, such as one from `POST /admin/simulate/code-list-review`, arrives decided.
