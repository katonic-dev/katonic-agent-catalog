### Who decides in the access security system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_access_authority_rules` gives the rules of who decides, each with the person who holds it. SE-AU-1 stands for every change of every security system.

| Rule | What it says | Who holds it |
|---|---|---|
| SE-AU-1 | Nobody decides on their own request: Nobody decides on a request they made, on their own access or on their own account. Their line manager in the company's register decides in their place. This stands for every change of every security system. | The person's line manager in the register. |
| SE-AU-11 | An assignment under privileged access review: The owner of the privileged role decides whether an assignment is kept or removed. Where the owner of the role has not started yet, the owner's line manager decides. The assignment of a service account is decided by the owner of the account. (SE-PA-4) | owner of the role: as the record names; line manager of the owner of the role: as the register names, when the owner of the role has not started yet; owner of the account: as the record names, when the account is a service account |
| SE-AU-12 | An account under account check: The identity security engineer decides whether an account is disabled or kept, and names the owner of a service account. | identity security engineer: Melyn Opie (EMP-3709) |
| SE-AU-13 | A change to an administrator group: The identity security engineer lets a change to an administrator group stand or orders it reversed. | identity security engineer: Melyn Opie (EMP-3709) |

The changes are tried on SEPV-8405, SEPV-8406, SEAK-8604 and SEGR-8704, which no agent's test uses, and on SEPV-8403, a case of Privileged Access Review Preparation. Every case below stands on any company date; the dates in the answers are those of 30 Nov 2026. Each call rests on a saved draft that agrees with the records on the item decided. An item is decided once in its review or check, and a refusal changes nothing. After a change, `POST /admin/reset/access` gives the start back.

#### An assignment is kept or removed in a privileged access review

`decide_privileged_assignment` decides on one assignment of the role under review. To remove takes the assignment out of the role and holds it apart with the day and the review. To go against the proposal needs a reason. The decisions are held on the review under `assignment_decisions`, and the review reads `certified` when every assignment of its role is decided.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| SEPV-8405, SEPA-8542 | SEPR-8 Payroll administrator, owned by Ines Wakefold (EMP-3014). The holder works in Finance, which the review does not name: propose remove. | EMP-3014, keep, no reason | 409: "To keep SEPA-8542 goes against the proposal of the review and needs a reason", with the sentence of the review. |
| SEPV-8405, SEPA-8542 | The same. | EMP-3014, remove | Applied. `get_privileged_review_proposals` does not list it, and three assignments wait. |
| SEPV-8405, SEPA-8541 | The role owner's own account, SEU-8161: propose keep. | EMP-3014, keep | 409, SE-AU-1: "Their line manager decides: Aurelio Banfield (EMP-3060)." |
| SEPV-8405, SEPA-8541 | The same. | EMP-3060, keep | Applied, as line manager in place of the owner of the role. |
| SEPV-8405, SEPA-8543 | svc-payroll-export, a service account used 89 days before: owner to confirm. | EMP-3014, keep | 409: "it is held by the owner of the account, Ansel Merriweather (EMP-3017)." |
| SEPV-8405, SEPA-8543 | The same. | EMP-3017, keep | Applied. |
| SEPV-8405, SEPA-8544 | Held by Melyn Opie (EMP-3709) of Information technology: propose keep. | EMP-3014, keep | Applied. With the other three decided, SEPV-8405 reads certified. |
| SEPV-8406, SEPA-8551 | SEPR-4 Mail administrator, owned by Kit Sandercock (EMP-3018); one assignment, used 89 days before: propose keep. | EMP-3018, keep | Applied, and SEPV-8406 reads certified. |
| SEPV-8403, SEPA-8522 | SEPR-6 Backup operator, owned by Ottoline Rouse (EMP-3135), who starts three days after the company date. Assigned 45 days before and never used: propose remove. | EMP-3135, remove | 409: "Ottoline Rouse (EMP-3135) starts on 3 Dec 2026, and a person who has not started decides nothing. By SE-AU-11 their line manager decides: Kit Sandercock (EMP-3018)." |
| SEPV-8403, SEPA-8522 | The same. | EMP-3018, remove | Applied, as line manager of the owner of the role. |

#### An account is disabled, kept or given an owner

`decide_checked_account` decides on one account of a check. A service account marked no owner is given an owner before anything else, and the owner is not on the leaver list and has started by the company date. To keep an account whose holder has left needs a reason, and so does either decision on a dormant account: the answer to whether it is still needed. An active or a disabled account has nothing to decide. The decisions are held on the check under `account_decisions`, and the check stays open.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| SEAK-8604, SEU-8163 | The holder left on 18 Nov 2026 and the account is enabled. | EMP-3709, disable | Applied. `get_account_check_accounts` reads it as already disabled. |
| SEAK-8604, SEU-8164 | svc-badgeprint, a service account with no owner. | EMP-3709, disable | 409, SE-DA-2: "a service account needs a new owner before anything else is done." |
| SEAK-8604, SEU-8164 | The same. | EMP-3709, name an owner, EMP-3153 | 409: "Corvin Fairleigh (EMP-3153) left on 18 Nov 2026 (SELV-1)". |
| SEAK-8604, SEU-8164 | The same. | EMP-3709, name an owner, EMP-3135 | 409: "Ottoline Rouse (EMP-3135) starts on 3 Dec 2026, and a service account is not given to a person who has not started." |
| SEAK-8604, SEU-8164 | The same. | EMP-3709, name an owner, EMP-3019 | Applied. The account reads active. |
| SEAK-8604, SEU-8165 | In use: active. | EMP-3709, disable | 409: "SEU-8165 is active, and nothing is to be decided on it." |
| SEAK-8604, SEU-8166 | Dormant, and held by the identity security engineer herself. | EMP-3709, disable, with a reason | 409, SE-AU-1: "Their line manager decides: Isaura Penhaligon (EMP-3700)." |
| SEAK-8604, SEU-8166 | The same. | EMP-3700, disable, with a reason | Applied. |
| SEAK-8604, SEU-8162 | Dormant, last used 75 days before. | EMP-3709, disable, no reason | 409: "ask the holder or owner whether it is still needed, and give the answer." |

#### A change to an administrator group stands or is ordered reversed

`decide_group_change` decides on one change in the window of a review. To let a change stand that is not marked matched needs a reason, and so does reversing one that is. An order to reverse opens an approved access ticket for the opposite change, from SEKT-901, approved at the time of day in `at`. The group itself is unchanged: an administrator makes the reversal, which then matches its ticket. The decisions are held on the review under `change_decisions`, and the review stays open. A change two reviews cover is decided once.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| SEGR-8704, SEGC-8741 | adm.j.kilbride added to SEAG-3 Firewall administrators: no ticket. | EMP-3709, reverse, at 10:15 | Applied. SEKT-901 asks for the account to be removed. |
| SEGR-8704, SEGC-8743 | e.stallard, a person's account, added to SEAG-2 Server administrators: no ticket. | EMP-3709, let it stand, no reason | 409: "To let SEGC-8743 stand needs a reason, as it is marked no ticket." |
| SEGR-8704, SEGC-8742 | adm.m.opie added to SEAG-2, matching SEKT-309: matched. It is the engineer's own account. | EMP-3709, let it stand | 409, SE-AU-1: "Their line manager decides: Isaura Penhaligon (EMP-3700)." |
| SEGR-8704, SEGC-8742 | The same. | EMP-3700, let it stand | Applied, with no reason asked. |
