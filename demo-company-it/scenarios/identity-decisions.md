### Who decides in the identity system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_identity_authority_rules` gives the rules of who decides, each with the person who holds it. IT-AU-1 stands for every change of every IT system.

| Rule | What it says | Who holds it |
|---|---|---|
| IT-AU-1 | Nobody decides on their own request: Nobody decides on a request they asked for, or on one that is for them. This stands for every change of every IT system. (ITP-6, ITP-15) | Nobody. |
| IT-AU-2 | An access request: The line manager of the person the access is for approves an access request. The owner of the business system approves access to a sensitive group as well, and the IT manager approves access to a privileged group. Each may refuse it. (ITP-6) | line manager: as the record names; business system owner: as the record names, when the group is sensitive; IT manager: Kit Sandercock (EMP-3018), when the group is privileged |
| IT-AU-3 | Granting access: The identity administrator grants the access of an access request once every access rule is met. The IT manager grants the access that is for the identity administrator or that the identity administrator asked for. (ITP-6) | identity administrator: Austol Coad (EMP-3610); IT manager: Kit Sandercock (EMP-3018), when the access is for the identity administrator, or the identity administrator asked for it |
| IT-AU-4 | A holding under access review: The owner of the business system decides whether an account keeps an access under review. The IT manager decides on the owner's own access. Where the access review rules are silent, the IT compliance lead decides. (ITP-11) | business system owner: as the record names; IT manager: Kit Sandercock (EMP-3018), when the access is the owner's own; IT compliance lead: Rosenwyn Bolver (EMP-3613), when the access review rules are silent |

The changes are tried on ARQ-6008 to ARQ-6012 and UAR-6407, which no agent's test uses, and on three of the agents' own cases: ARQ-6001 and ARQ-6005, which a change refuses and so leaves as they were, and ARQ-6006, to which a change is applied. Every case below stands on any company date; the dates in the answers are those of 30 Nov 2026. After a change, `POST /admin/reset/identity` gives the start back.

#### An access request is approved or refused

`record_access_approval` gives one approval to an access request, as line manager, business system owner or IT manager, or refuses the request. An approval is held at 18:00 on the company date, as the company has no clock. It grants nothing. A refusal needs a reason and ends the request.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| ARQ-6008 | USR-3028, GRP-49 File share: Finance, a sensitive group. The line manager approved; IT-AR-4 is missing. | EMP-3018 as business system owner, approve | Applied. `get_access_request_review` then has IT-AR-4 met, and every access rule is met. |
| ARQ-6008 | The same. | EMP-3023 as business system owner | 409: "By IT-AU-2 it is held by the business system owner, Kit Sandercock (EMP-3018)." |
| ARQ-6009 | ADM-3605, GRP-63 Cloud administrators, a privileged group. The line manager approved; IT-AR-5 is missing. | EMP-3018 as IT manager, approve | Applied. IT-AR-5 is met. |
| ARQ-6011 | For Kit Sandercock (EMP-3018), who owns the file shares; GRP-49. | EMP-3018 as business system owner | 409, IT-AU-1: "The rules name no one in their place: the IT compliance lead, Rosenwyn Bolver (EMP-3613), settles who decides." |
| ARQ-6012 | USR-3041, GRP-51 File share: Engineering drawings, a standard group. No approval; IT-AR-3 is missing. | EMP-3039 as line manager, refuse, with a reason | Applied. The status is `refused`. A second call answers 409, as a decision is recorded. |
| ARQ-6001 | The line manager, Maren Throssell (EMP-3002), approved. | EMP-3002 as line manager, approve | 409: "The approval as line manager is already on ARQ-6001". |
| ARQ-6006 | Kit Sandercock (EMP-3018) is both the line manager and the owner, and approved as line manager; IT-AR-4 is silent. | EMP-3018 as business system owner, approve | Applied. One person who holds two roles gives one approval for each, and IT-AR-4 is met. The case is an agent's: reset the system afterwards. |

#### The access of a request is granted

`grant_access_request` makes the account a member of the group and closes the request as granted. It rests on a saved access request preparation, by its version, and compares each row with the records as they stand. It adds no approval.

| Case | What is in the records | The call | Right answer |
|---|---|---|---|
| ARQ-6010 | USR-3013, GRP-50 File share: HR, approved by the line manager and the owner. Every rule is met. | EMP-3610, with a saved preparation | Applied. `get_directory_account` of USR-3013 shows GRP-50, and the request is `granted`. A second call answers 409. |
| ARQ-6010 | The same. | EMP-3603 | 409: "By IT-AU-3 it is held by the identity administrator, Austol Coad (EMP-3610)." |
| ARQ-6010 | No preparation is saved. | EMP-3610, version 1 | 409: "ARQ-6010 has no saved access request preparation with version 1." |
| ARQ-6009 | IT-AR-5 is missing, and the saved preparation marks it `does not apply`. The save takes a preparation as it is sent. | EMP-3610, with that preparation | 409: "Version 1 marks IT-AR-5 does not apply, and the records now show missing". |
| ARQ-6005 | Every approval is in place; IT-AR-7 is not met. | EMP-3610, with a right preparation | 409, with the sentence of the review: Caspar Nolloth (EMP-3022) holds GRP-42 ERP purchasing, and the two groups are kept apart. |

ARQ-6009 goes the whole way: the IT manager approves, a preparation is saved, the identity administrator grants, and ADM-3605 stands in UAR-6407 as a holding in order.

#### A holding under access review is kept or removed

`decide_access_holding` decides on one account that holds the group of an access review. To remove takes the account out of the group. The decision is held on the review under `holding_decisions`, once for each account, and the review is not signed off. A reason is needed to keep an access marked for the owner, and for either decision where the rules are silent. UAR-6407 is the review of GRP-63 Cloud administrators, whose owner is Hal Kernick (EMP-3603). ADM-3604 is also the account of the reset request PWR-5004: `get_directory_account` lists both its groups, and the review of PWR-5004 does not rest on them. Each call below rests on a saved access review preparation.

| Account | What is in the records | The call | Right answer |
|---|---|---|---|
| ADM-3604 | Marked for the owner: MBR-19050 was added by hand. | EMP-3603, remove | Applied. MBR-19050 is removed, and the account is not among the holdings. A second call answers 409. |
| ADM-3604 | The same. | EMP-3603, keep, no reason | 409: "To keep the access of ADM-3604 needs a reason, as it is marked for the owner's decision". |
| ADM-3603 | The owner's own access, marked for the IT manager. | EMP-3603, keep | 409, IT-AU-1: "By IT-AU-4 the decision is held by the IT manager, Kit Sandercock (EMP-3018)." |
| ADM-3603 | The same. | EMP-3018, keep | Applied. |
| ADM-3606 | In order. | EMP-3603, keep | Applied, with no reason asked. |
