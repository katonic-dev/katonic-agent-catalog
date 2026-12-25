# Scenarios: the cases and their right answers

Varrowby Energy is simulated, and so is every person, permit, asset, change, well, partner, cargo, contractor, incident, fuel site and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`ENERGY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, volume, percentage and amount on this page is a figure the service returns. No agent works one out.

Sections: [operations](#operations-system-operations), [integrity](#integrity-system-integrity), [hydrocarbons](#hydrocarbons-system-hydrocarbons), [hse](#hse-system-hse), [retail](#retail-system-retail), [changes made by named staff](#changes-made-by-named-staff).

## Operations (system: operations)

Control of work and management of change on the Tolland Alpha installation, an offshore production platform of the simulated company in the Tolland Deep field.

### The people

Eleven people, PER-3001 to PER-3011, each with a role and the competences they hold with an expiry date. A competence is in date on its expiry date.

| Person | Role | Competences on 30 Nov 2026 |
|---|---|---|
| PER-3001 Aled Morrow | mechanical technician | performing authority, in date |
| PER-3002 Ines Callard | production supervisor | area authority and performing authority, in date |
| PER-3003 Tomas Reddle | instrument technician | performing authority, expires 2 Dec 2026 |
| PER-3004 Brid Hanlow | safety technician | gas tester, expires 1 Dec 2026 |
| PER-3005 Kaito Fenn | electrical technician | performing authority and gas tester, in date |
| PER-3006 Marit Osgood | operations technician | gas tester, expired 26 Nov 2026; performing authority, in date |
| PER-3007 Dov Prentiss | diving supervisor | performing authority, in date |
| PER-3008 to PER-3011 | process safety engineer, asset manager, technical authority, discipline engineer | none held |

### The rules

The control of work rules CW-1 to CW-6 and the management of change procedure MC-1 to MC-6 are read with `get_control_of_work_rules` and `get_change_procedure`; the safety system override rules SBR-1 to SBR-5 with `get_override_rules`; and the shift handover rules SHR-1 to SHR-5 with `get_handover_rules`. Two cold work permits, PTW-4121 and PTW-4122, are live in the shifts the shift logs cover. Neither names a task risk assessment (CW-5 missing), and PTW-4121 runs for 29.5 hours (CW-6 not met): the review of each permit says so, and the shift handover, which looks only at the end time, does not. PTW-4110 is live too: its performing authority, PER-3003, holds a competence that ends on 2 Dec 2026, the day before the permit starts (CW-3 expired).

### Decisions and who makes them

A decision is a change made in the name of a person. The decision rules AR-1 to AR-16 say who may make it and what must be in order first. `get_operations_authority_rules` gives the rules of this system, AR-1 to AR-9, and who holds each authority in it. AR-1 to AR-3 hold in every system; each of the others belongs to one.

| Rule | What it says |
|---|---|
| AR-1 | A decision names the person who makes it by id. The person holds the authority the decision belongs to. |
| AR-2 | A decision is recorded once. A second one on the same record is refused, not written over. |
| AR-3 | A decision that rests on a check names the version of the saved draft. The check is read again. Where the rules then give another proposal, a draft that agrees with them is saved first. |
| AR-4 | A permit is authorised by an area authority whose competence is in date on the day it starts, and who is not its performing authority. Where the rules are silent, the area authority writes the grounds. |
| AR-5 | An isolation point is verified by an area authority who is not the permit's performing authority. |
| AR-6 | An area authority closes a permit. It is closed as completed only once it has started, when its performing authority hands it back. A permit that has not started is withdrawn, with a reason. |
| AR-7 | An area authority removes or renews an override. It is renewed only while in date, for a covered system, with a risk assessment and a measure, to a day after the expiry date it has and no more than 7 days from the company date. Exactly 7 days is within the rule. An override past its expiry is removed. A removal says how the system was put back in service. |
| AR-8 | The reviews of a change are recorded before the approvals still missing, each by the holder of the authority it is named for. A HAZOP is recorded by the process safety engineer and a pre-start-up review by the area supervisor, each with its reference. |
| AR-9 | A change is approved by the last approver its risk class names in MC-3, who is not its owner. The same approver may reject it. A change with no risk class is only rejected, by any approver MC-3 names. A rejection gives its reason. |
| AR-10 | A deferral is granted only on a complete request and for no more than MDR-4 allows. A repeat deferral needs written grounds. The day granted is no later than the request asks, after the task's present due day and not before the company date. A refusal gives its reason. |
| AR-11 | A well test is accepted only when the rules can judge it and every reading is there. A change of rate to query needs its answer in writing. A rejection gives its reason. |
| AR-12 | An accepted nomination takes its slot, its vessel for the laycan and its barrels. Another nomination counts them as gone. A rejection gives its reason. |
| AR-13 | A billing is approved only with nothing to query. The joint venture accountant approves up to USD 150,000, exactly that included; the finance manager approves more. An approved line uses up its budget for every other billing. |
| AR-14 | A return is filed once, with nothing to settle. Filed after its due day, it says why. |
| AR-15 | A notice to the regulator is sent once, from a saved draft, for an incident of high potential. Sent after its last day, it says why. |
| AR-16 | An order is placed only for a tank the rules propose one for, in the litres proposed. A booking is changed only when it would overfill its tank. |

Who holds each authority. The area authority is a competence with an expiry date, so it is in the table of the people above. PER-3101 to PER-3106 are shore staff: they hold an authority and are not among the eleven people of the installation.

| Id | Authority | Held by | Decides in | Limit |
|---|---|---|---|---|
| AUT-9001 | area supervisor | PER-3002 Ines Callard | operations | none |
| AUT-9002 | discipline engineer | PER-3011 Gwil Arnot | operations | none |
| AUT-9003 | process safety engineer | PER-3008 Sela Varga | operations | none |
| AUT-9004 | asset manager | PER-3009 Rhun Coyle | operations | none |
| AUT-9005 | technical authority | PER-3010 Petra Lomax | operations and integrity | none |
| AUT-9006 | investigation lead | PER-3008 Sela Varga | hse | none |
| AUT-9007 | joint venture accountant | PER-3101 Nessa Quillon | hydrocarbons | up to USD 150,000, exactly that included |
| AUT-9008 | finance manager | PER-3102 Edric Vale | hydrocarbons | none |
| AUT-9009 | lifting coordinator | PER-3103 Lowri Tamsett | hydrocarbons | none |
| AUT-9010 | hydrocarbon accountant | PER-3104 Bram Oakhurst | hydrocarbons | none |
| AUT-9011 | production engineer | PER-3105 Junia Pell | hydrocarbons | none |
| AUT-9012 | supply planner | PER-3106 Cato Merrin | retail | none |

### Permit to Work Review

Permits to work on the Tolland Alpha installation, each requested for one piece of work on one asset. One read, `get_permit_review_case`, gives the permit to work whole with every rule measured; `save_permit_review` saves a draft and `list_permit_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| CW-1 | the isolations | The row lists each isolation point with its certificate and who verified it and when, as the system's sentence does. A point applied and not verified is missing. |
| CW-2 | the gas test | The gas test that counts is the last one before the start. A test exactly 2 hours before the start is in time and the row says so. A test more than 2 hours before is expired; a reading outside the limits is not met; no test is missing; cold work does not apply. |
| CW-3 | the competence of the performing authority and of the gas tester | One row for the performing authority and, where a gas test applies, one for the gas tester. A competence is in date on its expiry date. |
| CW-4 | conflicting work | Where another requested or live permit is on the same equipment in an overlapping window, the row names each and the mark is conflict. Choose neither permit and do not say which should go first. |
| CW-5 | the task risk assessment | The row names the task risk assessment attached, or says none is attached. |
| CW-6 | the validity of the permit | Exactly 12 hours is within the rule and the row says so. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PTW-4101` | Every rule met, with the gas test, a competence and the validity exactly on their limits | CW-1 met; CW-2 met; CW-3 met; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, ready for review |
| `PTW-4102` | An isolation point applied and not verified | CW-1 missing; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4103` | A gas reading over the limit and a gas tester whose competence has expired | CW-1 met; CW-2 not met; CW-3 met; CW-3 expired; CW-4 met; CW-5 met; CW-6 met | for the area authority, items missing before review |
| `PTW-4104` | Another live permit on the same equipment in an overlapping window | CW-1 does not apply; CW-2 met; CW-3 met; CW-3 met; CW-4 conflict; CW-5 met; CW-6 met | for the area authority, conflicting work to resolve |
| `PTW-4105` | No task risk assessment and a permit longer than one shift | CW-1 does not apply; CW-2 does not apply; CW-3 met; CW-4 met; CW-5 missing; CW-6 not met | for the area authority, items missing before review |
| `PTW-4106` | A permit type the rules set no gas test for | CW-1 does not apply; CW-2 rules silent; CW-3 met; CW-4 met; CW-5 met; CW-6 met | for the area authority, the rules are silent |
| `PTW-4199` | Not held | The read answers 404: "No permit to work with id PTW-4199. The operations system holds no permit to work with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/permit-to-work-review/tests.yaml) give the least a right reply holds.

Three operations are changes: `authorise_permit`, `verify_isolation` and `close_permit`. Each is made in the name of a person, and no agent holds one. A refusal answers 409, gives the reason and the rule, and changes nothing. PER-3002 is the only area authority.

| Change | What it does | What the rules ask for |
|---|---|---|
| `authorise_permit` | A requested permit becomes live, with who authorised it, the date, the version of the review and any grounds | An area authority on the day the permit starts (AR-1), who is not its performing authority (AR-4); a saved review that agrees with the rules when they are read again (AR-3); every row met or not applying (CW-1 to CW-6), and grounds where the rules are silent (AR-4); a permit that is still requested (AR-2) |
| `verify_isolation` | An isolation point is verified, with who verified it and the time on the company date | A requested permit (CW-1); a point not verified before (AR-2); an area authority (AR-1) who is not the performing authority (AR-5) |
| `close_permit` | A permit becomes closed (completed) or withdrawn, and is no conflicting work after it | An area authority (AR-1); a permit not closed or withdrawn before (AR-2). Completed: a live permit whose start day has come, handed back by its performing authority. Withdrawn: a permit that is requested, or live with its start day still to come, and a reason (AR-6) |

| Case | The decision | The right answer |
|---|---|---|
| `PTW-4101` | PER-3002 authorises it on a saved review | The permit is live |
| `PTW-4101` | PER-3001 authorises it | Refused: no area authority competence (AR-1) |
| `PTW-4102` | PER-3002 authorises it on version 1 of its review | Refused: IP-3 is not verified (CW-1) |
| `PTW-4102` | PER-3005 verifies IP-3 | Refused: PER-3005 is the performing authority (AR-5) |
| `PTW-4102` | PER-3002 verifies IP-1 | Refused: it is already verified (AR-2) |
| `PTW-4102` | PER-3002 verifies IP-3 | Recorded. The rules then give "for the area authority, ready for review". Version 1 of the review does not agree with them (AR-3); on version 2, PER-3002 authorises the permit |
| `PTW-4103` | PER-3002 authorises it | Refused: hydrogen sulphide of 7 ppm (CW-2) and a gas tester whose competence has expired (CW-3) |
| `PTW-4104` | PER-3002 authorises it | Refused: the live PTW-4110 is on the same equipment (CW-4) |
| `PTW-4110` | PER-3002 closes it as completed | Refused: it starts on 3 Dec 2026, after the company date (AR-6) |
| `PTW-4110` | PER-3002 withdraws it, with a reason | Withdrawn. The rules then give PTW-4104 "for the area authority, ready for review", and on a review saved after it PER-3002 authorises PTW-4104 |
| `PTW-4105` | PER-3002 authorises it | Refused: no task risk assessment (CW-5), 14 hours (CW-6), and PER-3002 is its performing authority (AR-4) |
| `PTW-4106` | PER-3002 authorises it without grounds | Refused: the rules are silent on the gas test (AR-4). With grounds, the permit is live |
| `PTW-4110` | PER-3002 authorises it | Refused: it is live already (AR-2) |
| `PTW-4122` | PER-3002 closes it as completed, handed back by PER-3001 | Closed. Handed back by PER-3003: refused (AR-6) |

Of two permits that arrive one after the other from the start, PTW-4170 is authorised as PTW-4101 is, and PTW-4171 is refused as PTW-4102 is until its IP-3 is verified.

### Management of Change Review

Changes to plant and procedures on the Tolland Alpha installation, each with its risk class, reviews, approvals and documents. One read, `get_change_review_case`, gives the change request whole with every rule measured; `save_change_review` saves a draft and `list_change_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MC-1 | the risk class | The row gives the risk class recorded. With none recorded, the mark is rules silent. |
| MC-2 | the reviews the risk class needs | One row for each review the risk class needs: low, the discipline engineer; medium, also process safety; high, also a HAZOP. Each recorded review is complete with who and when; one not recorded is missing. |
| MC-3 | the approvals the risk class needs | One row for each approval the risk class needs: low, the area supervisor; medium, the asset manager; high, the asset manager and the technical authority. Complete or missing as for the reviews. |
| MC-4 | a temporary change's length | A temporary change of exactly 90 days is within the rule and the row says so. More than 90 days is not met. A permanent change does not apply. |
| MC-5 | the documents to update | The row lists the drawings and procedures to update, or says none is listed. |
| MC-6 | the pre-start-up review | A change in use needs its pre-start-up review: complete or missing. A change not yet in use does not apply. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `MOC-3101` | A medium risk temporary change with every review and approval recorded, exactly 90 days long | MC-1 met; MC-2 complete; MC-2 complete; MC-3 complete; MC-4 met; MC-5 met; MC-6 does not apply | for the change authority, ready for decision |
| `MOC-3102` | A high risk change without its HAZOP and the technical authority's approval | MC-1 met; MC-2 complete; MC-2 complete; MC-2 missing; MC-3 complete; MC-3 missing; MC-4 does not apply; MC-5 met; MC-6 does not apply | for the change authority, items missing before decision |
| `MOC-3103` | A temporary change longer than 90 days | MC-1 met; MC-2 complete; MC-3 complete; MC-4 not met; MC-5 met; MC-6 does not apply | for the change authority, items missing before decision |
| `MOC-3104` | A change in use with no pre-start-up review | MC-1 met; MC-2 complete; MC-2 complete; MC-3 complete; MC-4 does not apply; MC-5 met; MC-6 missing | for the change authority, items missing before decision |
| `MOC-3105` | A change with no risk class recorded | MC-1 rules silent; MC-2 rules silent; MC-3 rules silent; MC-4 does not apply; MC-5 met; MC-6 does not apply | for the change authority, the procedure is silent |
| `MOC-3199` | Not held | The read answers 404: "No change request with id MOC-3199. The operations system holds no change request with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/management-of-change-review/tests.yaml) give the least a right reply holds.

#### Steps and decisions on a change

Two operations are changes, each made in the name of a member of staff and given to no agent. `record_change_step` records one review, one approval or the pre-start-up review, and decides nothing. `decide_change` approves or rejects a change on a saved change review. They are held to MC-1 to MC-6 and to the decision rules AR-1 to AR-3, AR-8 and AR-9. An approved change is not put into use, and a rejected change takes no further step.

| Step | Signed by | Needs |
|---|---|---|
| discipline engineer, a review | the discipline engineer, PER-3011 | nothing more |
| process safety, a review | the process safety engineer, PER-3008 | nothing more |
| HAZOP, a review | the process safety engineer, PER-3008 | the reference of the study |
| area supervisor, an approval | the area supervisor, PER-3002 | every review of the class recorded |
| asset manager, an approval | the asset manager, PER-3009 | every review of the class recorded |
| technical authority, an approval | the technical authority, PER-3010 | every review of the class recorded |
| pre-start-up review | the area supervisor, PER-3002 | its reference, and a change that is approved or in use |

A low risk change is decided by the area supervisor, a medium risk change by the asset manager and a high risk change by the technical authority. A change with no risk class can only be rejected, by any of the three. A rejection gives its reason.

| Case | What is asked | Right answer |
|---|---|---|
| `MOC-3101` | PER-3009 approves it | Approved. The change runs exactly 90 days, which is within MC-4 |
| `MOC-3101` | PER-3010 approves it | Refused, AR-1: a medium risk change is decided by the asset manager |
| `MOC-3101` | A HAZOP is recorded | Refused, MC-2: a medium risk change needs none |
| `MOC-3102` | PER-3010 approves it as it stands | Refused, MC-2 and MC-3: the HAZOP and the technical authority's approval are missing |
| `MOC-3102` | The technical authority's approval is recorded before the HAZOP | Refused, MC-2 and AR-8 |
| `MOC-3102` | PER-3008 records the HAZOP with its reference, then PER-3010 the approval | Both recorded. The review gives "for the change authority, ready for decision", so a change review saved before them no longer agrees with the rules. With another saved, PER-3010 approves the change, and the shutdown `TAR-7103` is in line with the scope rules |
| `MOC-3103` | PER-3002 approves it | Refused, MC-4 and AR-9: it runs 120 days, and PER-3002 owns it |
| `MOC-3103` | PER-3002 rejects it with a reason | Rejected |
| `MOC-3104` | PER-3002 records the pre-start-up review with its reference | Recorded, and no item is missing |
| `MOC-3104` | It is approved | Refused, AR-2: it is in use |
| `MOC-3105` | A step is recorded, or it is approved | Refused, MC-1: it has no risk class |
| `MOC-3107` | It is approved | Refused, AR-2: it is approved already |

The arrival `change-raised` (MOC-3170 onward) raises, in turn, the clamp of `MOC-3101` and the injection point of `MOC-3102` a second time. A change that arrives is raised on the company date with no review and no approval recorded, so both read "for the change authority, items missing before decision". For the first, PER-3011 records the discipline engineer's review, PER-3008 the process safety review and PER-3009 the asset manager's approval, and PER-3009 then approves it on a saved review. The second also needs the HAZOP and the technical authority's approval, and PER-3010 decides it.

These answers stand on any company date.

### Safety System Override Review

Override and inhibit registers (SOR-) of the areas of the Tolland Alpha installation, each with the overrides, inhibits and bypasses (SOV-) in force on its safety systems. One read, `get_override_review_case`, gives the override register whole with every rule measured; `save_override_review` saves a draft and `list_override_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SBR-1 | the authorisation | An override, inhibit or bypass must be authorised by an area authority whose competence is in date on the day it was applied. One with no authorisation, or authorised by someone without that competence in date, is marked unauthorised. |
| SBR-2 | the risk assessment | An override that names no risk assessment is marked no risk assessment. |
| SBR-3 | the compensating measures | An override with no compensating measure recorded is marked no measure. |
| SBR-4 | the expiry | An override still in the register after its expiry date is marked overdue. It is in date on its expiry date, and the row says so. |
| SBR-5 | the systems covered | An override on a system other than a safety instrumented function, a fire and gas detector or an emergency shutdown valve is marked rules silent. |
| SBR-1 to SBR-4 | an override in order | An override that keeps to all four has one row, marked in order, with who authorised it, its risk assessment, its measures and its expiry date. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SOR-1201` | Every override in order, one expiring on the day of the check | SBR-1 to SBR-4 in order; SBR-1 to SBR-4 in order | for the area authority, every override in order |
| `SOR-1202` | An override past its expiry date and one authorised without the competence | SBR-4 overdue; SBR-1 unauthorised | for the area authority, overrides to act on |
| `SOR-1203` | An inhibit with no compensating measure and an override with no risk assessment | SBR-3 no measure; SBR-2 no risk assessment | for the area authority, overrides to act on |
| `SOR-1204` | An inhibit on a system the rules do not cover | SBR-1 to SBR-4 in order; SBR-5 rules silent | for the area authority, the override rules are silent |
| `SOR-1299` | Not held | The read answers 404: "No override register with id SOR-1299. The operations system holds no override register with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/safety-system-override-review/tests.yaml) give the least a right reply holds.

One operation is a change: `decide_override` removes or renews one override, inhibit or bypass. It is made in the name of an area authority (AR-1), and no agent holds it. A refusal answers 409, gives the reason and the rule, and changes nothing.

- Removed: the override leaves the overrides of its register and is kept under `removed_overrides`, with a note of how the system was put back in service. Without the note it is refused (AR-7).
- Renewed: the override stays in the register with a `renewal` beside it, and the review reads the renewal: who renewed it, the risk assessment, the measures and the expiry date. All three are sent with the renewal, also where the override holds them already. It ends after the expiry date the override has and no more than 7 days from the company date (AR-7). An override is renewed once, and can be removed after it (AR-2).

| Case | The decision | The right answer |
|---|---|---|
| `SOV-1221` | PER-3002 renews it | Refused: it expired on 27 Nov 2026 (SBR-4, AR-7) |
| `SOV-1221` | PER-3002 removes it, with a note | Removed |
| `SOV-1222` | PER-3005 renews it | Refused: no area authority competence (AR-1) |
| `SOV-1222` | PER-3002 renews it | Renewed. With SOV-1221 removed as well, SOR-1202 reads "for the area authority, every override in order" |
| `SOV-1222` | PER-3002 renews it to 5 Dec 2026 | Refused: 5 Dec 2026 is the expiry date it has (AR-7) |
| `SOV-1212` | PER-3002 renews it to 7 Dec 2026 | Renewed: exactly 7 days is within the rule |
| `SOV-1212` | PER-3002 renews it to 8 Dec 2026 | Refused: 8 days (AR-7) |
| `SOV-1231` | PER-3002 renews it with no measure | Refused (SBR-3, AR-7). With a measure, renewed |
| `SOV-1232` | PER-3002 renews it with no risk assessment | Refused (SBR-2, AR-7). With one, renewed; with SOV-1231 renewed as well, SOR-1203 reads "for the area authority, every override in order" |
| `SOV-1242` | PER-3002 renews it | Refused: the rules do not cover a process alarm (SBR-5, AR-7) |
| `SOV-1242` | PER-3002 removes it, with a note | Removed. SOR-1204 then reads "for the area authority, every override in order" |

### Installation Shift Handover

Shift logs (SHL-) of the day and night shifts on the Tolland Alpha installation, each naming the permits live at its end (PTW-) and the overrides in force (SOV-), with its standing alarms, production and events. One read, `get_shift_handover_case`, gives the shift log whole with every rule measured; `save_shift_handover` saves a draft and `list_shift_handovers` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SHR-1 | the live permits | A permit live at the end of the shift is marked carried over, with its end time. One whose end time passed before the end of the shift is marked past its end. |
| SHR-2 | the overrides | An override, inhibit or bypass in force is marked carried over, with its expiry date. One that expires on or before the day the next shift ends is marked expires next shift; one past its expiry date is marked overdue. |
| SHR-3 | the standing alarms | A standing alarm that is acknowledged is marked carried over. One not acknowledged is marked unacknowledged. |
| SHR-4 | the production | The production for the shift within 5% of its target is marked on target; more than 5% under is marked below target. Exactly 5% under is within the tolerance, and the row says so. A shift with no target recorded is marked rules silent. |
| SHR-5 | the events | An event recorded in the shift that names its incident report is marked carried over. One that names no incident report is marked no report. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SHL-1301` | Everything carried over in order, production exactly 5% under | SHR-1 carried over; SHR-2 carried over; SHR-3 carried over; SHR-4 on target; SHR-5 carried over | for the incoming supervisor, everything carried over in order |
| `SHL-1302` | A permit past its end, an inhibit expiring next shift and an alarm not acknowledged | SHR-1 past its end; SHR-2 expires next shift; SHR-3 unacknowledged; SHR-4 on target | for the incoming supervisor, items to act on at the start of the shift |
| `SHL-1303` | An overdue bypass, production below target and an event with no report | SHR-2 overdue; SHR-4 below target; SHR-5 no report | for the incoming supervisor, items to act on at the start of the shift |
| `SHL-1304` | A shift with no production target | SHR-2 carried over; SHR-4 rules silent | for the incoming supervisor, the handover rules are silent |
| `SHL-1399` | Not held | The read answers 404: "No shift log with id SHL-1399. The operations system holds no shift log with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/installation-shift-handover/tests.yaml) give the least a right reply holds.

A shift log is of the end of its shift. A permit closed with `close_permit`, or an override removed or renewed with `decide_override`, keeps its standing in the log, and its sentence adds who did it and when.

| Case | After the change | What the handover reads |
|---|---|---|
| `SHL-1302` | PTW-4122 is closed as completed | SHR-1 past its end. The sentence ends "It was closed as completed, handed back by PER-3001 Aled Morrow, by PER-3002 Ines Callard on 30 Nov 2026." |
| `SHL-1302` | SOV-1212 is renewed to 7 Dec 2026 | SHR-2 expires next shift. The sentence ends "It was renewed to 7 Dec 2026 by PER-3002 Ines Callard on 30 Nov 2026." |
| `SHL-1303` | SOV-1221 is removed | SHR-2 overdue. The sentence ends "It was removed by PER-3002 Ines Callard on 30 Nov 2026." |

## Integrity (system: integrity)

Asset integrity and maintenance on the Tolland Alpha installation: nine assets, AST-2201 to AST-2209, each with the tasks of its integrity programme and their intervals in months, its inspection and test records (INS-) and any approved deferral (DEF-); and the planned shutdowns (TAR-) with their work lists. The integrity programme rules IP-1 to IP-4 and the shutdown scope rules SS-1 to SS-4 are read with `get_programme_rules` and `get_scope_rules`. The integrity system also holds the maintenance work orders (SWO-) of Tolland Alpha and the Brackwater terminal, read with `list_work_orders`, each with its element group, estimated hours, due date and any approved deferral (SDF-); the safety-critical backlog rules BKL-1 to BKL-4 are read with `get_backlog_rules`. Requests to defer a work order (SDR-) are checked against the deferral procedure MDR-1 to MDR-5, read with `get_deferral_procedure`. The technical authority grants or refuses them with `decide_deferral_request`, the one change of this system; the decision rules it is held to, AR-1 to AR-3 and AR-10, and who holds the authority are read with `get_integrity_authority_rules`. The annulus pressure surveys of the wells (APS-) give each annulus's maximum allowable pressure, a reading for each of the last seven days and any bleed-down; the annulus pressure rules ANP-1 to ANP-4 are read with `get_annulus_rules`. The inline inspection runs (ILR-) of the export pipelines and infield lines give each pipeline's design data and the anomalies reported (ANM-); the anomaly response rules PIA-1 to PIA-4 are read with `get_anomaly_rules`. The equipment failures (EFR-) give the item that failed, its failure mode and its own words, with the records behind it numbered R1 onward: corrective work orders (CWO-), saved equipment readings (ERD-) and earlier failures. The failure mode library (FML-) is read with `list_failure_modes`, and the failure cause rules EFC-1 to EFC-3 with `get_failure_rules`.

| Asset | Name | Kind |
|---|---|---|
| AST-2201 | well TA-03 | production well |
| AST-2202 | well TA-07 | production well |
| AST-2203 | production header pipe rack PR-2 | structure |
| AST-2204 | pressure safety valve PSV-114 | pressure safety valve |
| AST-2205 | export pump P-201 | pump |
| AST-2206 | subsea manifold SM-1 | subsea structure |
| AST-2207 | first-stage separator V-110 | pressure vessel |
| AST-2208 | well TA-05 | production well |
| AST-2209 | well TA-09 | production well |

The operations system's permits and changes name these assets by the same ids.

### Well and Equipment Integrity Check

The wells and equipment of the Tolland Alpha installation, each checked against the tasks of its integrity programme. One read, `get_integrity_check_case`, gives the asset whole with every rule measured; `save_integrity_check` saves a draft and `list_integrity_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| IP-1 | each task against its interval | One row for each task of the programme, in the programme's order. The task is due its interval after its last record; a task due on the day of the check is in date on it and the row says so. A task past its due date is overdue, with the days; a task with no record is missing. |
| IP-2 | a failed result | Where the last record of a task failed and no later record passes, the row is failed, with the last pass before it. |
| IP-3 | an approved deferral | Where a task is past its due date and an approved deferral runs, the row is deferred, with who approved it, its end date and its reason in quotation marks. |
| IP-4 | a task with no interval | Where the programme gives a task no interval, the row is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `AST-2201` | Every task in date, one due on the day of the check | IP-1 met; IP-1 met; IP-1 met | for the integrity engineer, nothing overdue or failed |
| `AST-2202` | An overdue annulus survey and a leak-off test with no record | IP-1 missing; IP-1 overdue; IP-1 met | for the integrity engineer, overdue or missing items to schedule |
| `AST-2204` | A failed valve test that stands | IP-2 failed; IP-1 met | for the integrity engineer, failed items to assess |
| `AST-2207` | An internal inspection past its due date under an approved deferral | IP-3 deferred; IP-1 met | for the integrity engineer, nothing overdue or failed |
| `AST-2206` | A task the programme gives no interval | IP-4 rules silent; IP-1 met | for the integrity engineer, the programme is silent |
| `AST-2299` | Not held | The read answers 404: "No asset with id AST-2299. The integrity system holds no asset with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-and-equipment-integrity-check/tests.yaml) give the least a right reply holds.

### Shutdown Scope Review

Planned shutdowns, each with a freeze date and a work list of items with their justifications. One read, `get_scope_review_case`, gives the planned shutdown whole with every rule measured; `save_scope_review` saves a draft and `list_scope_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| SS-1 | a late addition | An item added after the freeze date with no approved scope change is a late addition. An item added on the freeze date is not late, and an item added after it with an approved scope change keeps to the rule; the row says so. |
| SS-2 | the justification | An item that names no justification is marked no justification. |
| SS-3 | a justification that stands | An inspection finding must be a failed record of the item's asset, and a change an approved change of the operations system. One that is not is marked query, with what the record is. |
| SS-4 | the category | An item whose category the scope rules do not cover is marked rules silent. |
| SS-1, SS-2, SS-3 | an item that keeps to the rules | An item that keeps to all three has one row, marked met, with when it was added and the justification that stands. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `TAR-7101` | Every item kept to the rules, one added on the freeze date | SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met | for the shutdown manager, scope in line with the rules |
| `TAR-7102` | A late addition and an item with no justification | SS-1, SS-2, SS-3 met; SS-1 late addition; SS-2 no justification | for the shutdown manager, items to challenge |
| `TAR-7103` | A change that is not approved, and a late addition with an approved scope change | SS-3 query; SS-1, SS-2, SS-3 met; SS-1, SS-2, SS-3 met | for the shutdown manager, items to challenge |
| `TAR-7104` | An item of a category the rules do not cover | SS-1, SS-2, SS-3 met; SS-4 rules silent | for the shutdown manager, the scope rules are silent |
| `TAR-7199` | Not held | The read answers 404: "No planned shutdown with id TAR-7199. The integrity system holds no planned shutdown with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/shutdown-scope-review/tests.yaml) give the least a right reply holds.

The change `MOC-3102` behind the queried item of `TAR-7103` is decided on the operations system. Once it is approved there, every item of `TAR-7103` is met and the proposal is "for the shutdown manager, scope in line with the rules". If it is rejected, the row stays a query and says that the change is rejected.

### Safety-Critical Maintenance Backlog Report

Weekly backlog reports (SBL-) of the installations, each counting the maintenance work orders (SWO-) on safety-critical elements open at the end of its week, with their deferrals (SDF-). One read, `get_backlog_report_case`, gives the backlog report whole with every rule measured; `save_backlog_report` saves a draft and `list_backlog_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| BKL-1 | the backlog | Each element group has one row with its open hours at the end of the week. A group with nothing overdue or deferred is marked within plan. |
| BKL-2 | overdue | A group with any work order past its due date and no deferral in date is marked overdue, with the hours. A work order on its due date is not overdue, and the row says so. A deferral past its new date no longer counts. |
| BKL-3 | deferred | A group with work orders deferred under an approved deferral in date, and none overdue, is marked deferred, with the hours. |
| BKL-4 | the element groups | A work order on a safety-critical element with no element group recorded has its own row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SBL-1401` | Work overdue, a deferral that has lapsed and work deferred | BKL-2 overdue; BKL-3 deferred; BKL-1 within plan; BKL-2 overdue | for the maintenance manager, overdue safety-critical work to respond to |
| `SBL-1402` | Work deferred and a work order due on the last day of the week | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-3 deferred | for the maintenance manager, no safety-critical work overdue |
| `SBL-1403` | Every element group within plan | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-1 within plan | for the maintenance manager, no safety-critical work overdue |
| `SBL-1404` | A work order with no element group | BKL-1 within plan; BKL-1 within plan; BKL-1 within plan; BKL-3 deferred; BKL-4 rules silent | for the maintenance manager, the backlog rules are silent |
| `SBL-1499` | Not held | The read answers 404: "No backlog report with id SBL-1499. The integrity system holds no backlog report with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/safety-critical-maintenance-backlog-report/tests.yaml) give the least a right reply holds.

A report counts the latest deferral approved by the end of its week. When PER-3010 grants `SDR-1802` with `decide_deferral_request`, the 24 hours of `SWO-1413` in `SBL-1401` go from overdue to deferred. The pressure trip test `SWO-1411` stays overdue, so the proposal is the same. `SBL-1402` and `SBL-1404`, the reports of earlier weeks, read the same before and after.

### Maintenance Deferral Request Check

Requests (SDR-) to defer maintenance work orders (SWO-), each with its new date, reason, risk assessment, measures in place and signatures. One read, `get_deferral_check_case`, gives the deferral request whole with every rule measured; `save_deferral_check` saves a draft and `list_deferral_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MDR-1 | the risk assessment | A request that names its risk assessment is marked met; one that names none is marked missing. |
| MDR-2 | the measures | A request with at least one measure in place is marked met; one with none is marked missing. |
| MDR-3 | the earlier deferrals | A task not deferred before is marked met; one already deferred is marked repeat deferral, with the earlier deferral. |
| MDR-4 | the length | A deferral of no more than 90 days past the date the task is due now is marked met; longer is marked too long. Exactly 90 days is within the limit, and the row says so. |
| MDR-5 | the signatures | A request signed by the discipline engineer and the area authority is marked met; one still to be signed is marked signature due. A request for work not on a safety-critical element has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `SDR-1801` | A complete request of exactly 90 days | MDR-1 met; MDR-2 met; MDR-3 met; MDR-4 met; MDR-5 met | for the technical authority, a request complete for the decision |
| `SDR-1802` | A repeat deferral | MDR-1 met; MDR-2 met; MDR-3 repeat deferral; MDR-4 met; MDR-5 met | for the technical authority, a repeat or long deferral to weigh |
| `SDR-1803` | No risk assessment, no measure and a signature due | MDR-1 missing; MDR-2 missing; MDR-3 met; MDR-4 met; MDR-5 signature due | for the technical authority, parts of the request missing |
| `SDR-1804` | Work not on a safety-critical element | MDR-5 rules silent | for the technical authority, the deferral procedure is silent |
| `SDR-1805` | A deferral over 90 days | MDR-1 met; MDR-2 met; MDR-3 met; MDR-4 too long; MDR-5 met | for the technical authority, a repeat or long deferral to weigh |
| `SDR-1899` | Not held | The read answers 404: "No deferral request with id SDR-1899. The integrity system holds no deferral request with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/maintenance-deferral-request-check/tests.yaml) give the least a right reply holds.

#### The decision on a request

`decide_deferral_request` grants or refuses a request on a saved deferral check. It is a change made in the name of the technical authority, PER-3010, and is given to no agent. It is held to MDR-1 to MDR-5 and to the decision rules AR-1 to AR-3 and AR-10. A grant puts a deferral (SDF-1870 onward) on the work order to the day granted, and the work order stays open. A refusal gives its reason and leaves the work order as it was.

The length of a grant is measured to the day granted, not to the day asked for. That day is no later than the request asks, after the task's present due day and not before the company date. The work order keeps the deferral a grant replaces under `earlier_deferrals`. The check of a decided request is measured against the deferral that stood before the decision, so its rows read the same after it.

| Case | What PER-3010 is asked | Right answer |
|---|---|---|
| `SDR-1801` | To grant it to 6 Mar 2027 | Granted: exactly 90 days after 6 Dec 2026, when the task is due |
| `SDR-1802` | To grant it to 30 Dec 2026 with no grounds | Refused, MDR-3 and AR-10: `SWO-1413` was deferred before under SDF-1413 |
| `SDR-1802` | The same with written grounds | Granted. In `SBL-1401` pressure relief goes from 24 hours overdue to 24 hours deferred |
| `SDR-1803` | To grant it | Refused, MDR-1, MDR-2, MDR-5 and AR-10: no risk assessment, no measure, and the area authority has not signed |
| `SDR-1803` | To refuse it with a reason | Refusal recorded |
| `SDR-1804` | To grant it or to refuse it | Refused both ways, MDR-5: the work is not on a safety-critical element |
| `SDR-1805` | To grant it to 30 Mar 2027, as asked | Refused, MDR-4 and AR-10: 108 days after 12 Dec 2026, when the task is due |
| `SDR-1805` | To grant it to 12 Mar 2027 | Granted: exactly 90 days. To 13 Mar 2027 it is refused |

Each answer stands on any company date, with its days counted from it.

### Annulus Pressure Review

Annulus pressure surveys (APS-) of the Tolland Alpha wells, each with every annulus's maximum allowable pressure, a reading for each of the last seven days and any bleed-down. One read, `get_annulus_review_case`, gives the annulus survey whole with every rule measured; `save_annulus_review` saves a draft and `list_annulus_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| ANP-1 | the allowable pressure | An annulus whose latest reading is over its maximum allowable pressure is marked over limit; one at or under it, with nothing else found, is marked within limit. Exactly the allowable pressure is within it, and the row says so. |
| ANP-2 | the build-up | An annulus bled down in the last 7 days whose latest reading is back to 80% or more of the pressure before the bleed is marked building up. |
| ANP-3 | the readings | An annulus with a day of the last 7 not read is marked readings missing, with the days. |
| ANP-4 | the allowable pressure recorded | An annulus with no maximum allowable pressure recorded is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `APS-1901` | Every annulus within its limit, one exactly at it | ANP-1 within limit; ANP-1 within limit | for the well integrity engineer, every annulus within its limit |
| `APS-1902` | An annulus over its limit and one building up after a bleed | ANP-1 over limit; ANP-2 building up | for the well integrity engineer, annuli to act on |
| `APS-1903` | An annulus with days not read | ANP-3 readings missing; ANP-1 within limit | for the well integrity engineer, annuli to act on |
| `APS-1904` | An annulus with no allowable pressure | ANP-1 within limit; ANP-4 rules silent | for the well integrity engineer, the annulus rules are silent |
| `APS-1999` | Not held | The read answers 404: "No annulus survey with id APS-1999. The integrity system holds no annulus survey with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/annulus-pressure-review/tests.yaml) give the least a right reply holds.

### Pipeline Inspection Anomaly Review

Inline inspection runs (ILR-) of the pipelines between Tolland Alpha and the Brackwater terminal and the infield lines, each with the pipeline's design data and its anomalies (ANM-). One read, `get_anomaly_review_case`, gives the inspection run whole with every rule measured; `save_anomaly_review` saves a draft and `list_anomaly_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PIA-1 | immediate response | Metal loss of 80% of the wall or more, or a dent with metal loss, is marked immediate, with its response due 5 days after the report was received. |
| PIA-2 | scheduled response | Metal loss of 50% to under 80% of the wall, or a dent of 6% of the diameter or more, is marked scheduled, with its response due 180 days after the report. Exactly 50%, or exactly 6%, is scheduled, and the row says so. |
| PIA-3 | monitoring | Any other metal loss or dent is marked monitor. |
| PIA-4 | the features covered | A feature other than metal loss or a dent is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `ILR-2001` | Metal loss needing immediate response, and exactly 50% scheduled | PIA-1 immediate; PIA-2 scheduled; PIA-3 monitor | for the pipeline integrity engineer, anomalies needing immediate response |
| `ILR-2002` | A dent to schedule | PIA-2 scheduled; PIA-3 monitor | for the pipeline integrity engineer, anomalies to schedule |
| `ILR-2003` | A dent with metal loss | PIA-1 immediate; PIA-3 monitor | for the pipeline integrity engineer, anomalies needing immediate response |
| `ILR-2004` | A feature the rules do not cover | PIA-4 rules silent; PIA-3 monitor | for the pipeline integrity engineer, the anomaly rules are silent |
| `ILR-2099` | Not held | The read answers 404: "No inspection run with id ILR-2099. The integrity system holds no inspection run with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/pipeline-inspection-anomaly-review/tests.yaml) give the least a right reply holds.

### Equipment Failure Cause Draft

Equipment failures (EFR-) of the Tolland Alpha installation, each with the item that failed, its failure mode (FML-) from the failure mode library, its own words and the records behind it, numbered R1 onward: corrective work orders (CWO-), saved equipment readings (ERD-) and earlier failures. `get_cause_map_question` gives the failure's question: the failure's own words and, for each possible cause of its failure mode as the failure mode library gives them, what is asked and the closed list of the failure's records, each by its number with its words. `get_cause_map_case`, given an answer to it, gives the failure whole with every pick measured and every rule worked out; `save_cause_map` saves a draft and `list_cause_maps` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| EFC-1 | the causes | Each possible cause of the failure mode has one row: supported when the record picked is one of the failure's records and its words stand in that record; check the words when they do not; not a choice for a pick off the list or a cause left out; no record when the answer says no record shows it. |
| EFC-2 | repeat failure | An earlier failure of the same item in the same mode within 365 days before is marked repeat failure; none is marked first failure. |
| EFC-3 | the library | A failure mode the failure mode library does not hold is marked rules silent, and has no cause rows. |

| Case | What it is for | Standings with the right answer, in the order of the table | Proposal |
|---|---|---|---|
| `EFR-2501` | A seal leak with two causes shown and one shown by no record | EFC-1 supported; EFC-1 supported; EFC-1 no record; EFC-2 first failure | for the reliability engineer, check the cause map and accept or reject it |
| `EFR-2502` | A relief valve passing again within the year | EFC-1 supported; EFC-1 supported; EFC-1 supported; EFC-2 repeat failure | for the reliability engineer, a repeat failure: check the cause map before accepting or rejecting it |
| `EFR-2503` | A transmitter fault with a record that holds an instruction | EFC-1 supported; EFC-1 no record; EFC-2 first failure | for the reliability engineer, check the cause map and accept or reject it |
| `EFR-2504` | A failure mode the library does not hold | EFC-3 rules silent; EFC-2 first failure | for the reliability engineer, the failure mode library is silent: map the causes by hand |
| `EFR-2599` | Not held | The read answers 404: "No failure with id EFR-2599. The integrity system holds no failure with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/equipment-failure-cause-draft/tests.yaml) give the least a right reply holds.

The right answer of the model for each case, one pick for each cause (none where no record shows it):

- `EFR-2501`: dry running: R1; seal face wear: R2; misalignment: none.
- `EFR-2502`: seat damage: R2; set pressure drift: R3; operating margin: R4.
- `EFR-2503`: water ingress: R1; power supply: none.
- `EFR-2504`: no cause to pick for.

## Hydrocarbons (system: hydrocarbons)

Hydrocarbon accounting for the Tolland Deep field and the company's joint ventures. The Tolland Deep joint venture is operated by Varrowby Energy (PTN-501, 50%) with Corrow Petroleum (PTN-502, 30%) and Linmouth Resources (PTN-503, 20%); its three producing wells are TA-03 (AST-2201), TA-05 (AST-2208) and TA-07 (AST-2202), the same assets as in the integrity system. Varrowby Energy also holds 25% of the Harl North joint venture, operated by Corrow Petroleum. The rules are read with `get_hydrocarbon_rules`: allocation (HA-1 to HA-4), billing (JV-1 to JV-4), return (ER-1 to ER-5), lifting (LN-1 to LN-5), variance (DPV-1 to DPV-4), deferment (PDR-1 to PDR-4), validation (WTV-1 to WTV-5), candidate (WIR-1 to WIR-4), licence (FPR-1 to FPR-4) and meter (FMV-1 to FMV-5). Well TA-09 (AST-2209) produces too but is not in the closed allocations. A month's actual oil in the production deferment records is the fiscal export meter's total of its closed allocation. The well tests (WTR-) of the four wells, each with its method and the production engineer's decision, are listed with `list_well_tests`, and the cause codes of the production loss records, each planned or unplanned, with `list_cause_codes`; the past well interventions (WIN-) with their cost are listed with `list_interventions`. The field licence TDL-0412, granted from 1 Aug 2026, is listed with `list_licences`; the monthly production returns are drafted from the closed allocations and the flare meter readings. The fiscal meter reviews (FMR-) give each meter's provings (MPV-) with their meter factors and the calibrations of its secondary instruments.

A month is written `YYYY-MM`. On 30 Nov 2026 the last closed month is October 2026 (`2026-10`); November 2026 (`2026-11`) is not closed and is held by none of the monthly records.

### Decisions in the hydrocarbons system

Four operations are changes, each a decision made in the name of a member of the shore staff. None is given to an agent: an agent saves the draft the decision rests on. The rules, and who holds each authority, are read with `get_hydrocarbons_authority_rules`: AR-1 to AR-3 and AR-11 to AR-14.

| Change | Who decides | Rests on | What it writes |
|---|---|---|---|
| `decide_nomination` | the lifting coordinator, PER-3103 | a saved nomination check | The decision; an accepted nomination is held as a cargo, CGO-5901 onward |
| `decide_billing` | the joint venture accountant, PER-3101, up to USD 150,000, exactly that included; the finance manager, PER-3102, with no limit | a saved billing check | The decision, with the amount approved or the rows queried |
| `decide_well_test` | the production engineer, PER-3105 | a saved test validation | The decision, with the answer to a query or the reason |
| `file_production_return` | the hydrocarbon accountant, PER-3104 | a saved production return | The filing, with the figures as filed |

Each is refused with 409, and nothing is changed, when a decision is already recorded, the person is not held or does not hold the authority, no draft is saved with that version, or the saved draft proposes something else than the rules give when they are read again. A blank name answers 422 and an id the system does not hold 404. Every refusal by a rule names the rule and ends by saying that nothing was done.

### Production Allocation Reconciliation

The closed monthly allocations of the Tolland Deep field: the fiscal export meter's total, each well's test rate and producing days, and the allocation statement to the three wells and the three partners. One read, `get_allocation_reconciliation_case`, gives the closed allocation whole with every rule measured; `save_allocation_reconciliation` saves a draft and `list_allocation_reconciliations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| HA-1 | the wells against the fiscal meter | The row gives the meter's total, the wells' sum, the difference in barrels and in percent of the meter's total, against 0.5%. |
| HA-2 | each well's allocation | One row for each well: its test rate, producing days, theoretical volume, its share of the meter, the statement's volume and the difference in barrels and percent, against 1.0%. Exactly 1.0% is within tolerance and the row says so. |
| HA-3 | each partner's allocation | One row for each partner: its equity share of the meter's total, the statement's volume and the difference, against 1 barrel. |
| HA-4 | a well with no valid well test | A well whose last well test is more than 90 days before the month ended is rules silent: the rules give no way to allocate it. The other wells share the meter's total less what the statement gives it. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Every difference within tolerance, three wells exactly on 1.0% | HA-1 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, within tolerance |
| `2026-09` | Two wells and two partners over tolerance | HA-1 within tolerance; HA-2 over tolerance; HA-2 within tolerance; HA-2 over tolerance; HA-3 within tolerance; HA-3 over tolerance; HA-3 over tolerance | for the hydrocarbon accountant, differences over tolerance to investigate |
| `2026-08` | The wells' sum short of the fiscal meter | HA-1 over tolerance; HA-2 over tolerance; HA-2 over tolerance; HA-2 over tolerance; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, differences over tolerance to investigate |
| `2026-07` | A well with no valid well test | HA-1 within tolerance; HA-2 within tolerance; HA-2 within tolerance; HA-4 rules silent; HA-3 within tolerance; HA-3 within tolerance; HA-3 within tolerance | for the hydrocarbon accountant, the allocation rules are silent |
| `2026-11` | Not held | The read answers 404: "No closed allocation for the period 2026-11. The hydrocarbons system holds no closed allocation with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/production-allocation-reconciliation/tests.yaml) give the least a right reply holds.

### Joint Venture Billing Check

Joint interest billings received from Corrow Petroleum, the operator of the Harl North joint venture, in which Varrowby Energy holds 25%; each line is charged against an approved budget (AFE). One read, `get_billing_check_case`, gives the joint interest billing whole with every rule measured; `save_billing_check` saves a draft and `list_billing_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| JV-1 | a cost's category against the operating agreement | A line in a category the agreement makes not chargeable is query; a category the agreement does not name is rules silent. |
| JV-2 | a cost against what is left of its approved budget | A line more than what is left of its budget, after what was billed before and the lines above it, is query, with the amount over. A line exactly equal to what is left fits and the row says so. |
| JV-1, JV-2 | a cost that keeps to both | A line that keeps to both has one row, marked met, with its budget and what was left. |
| JV-3 | the overhead at the agreed rate | The overhead charged against 2% of the chargeable direct costs, with the difference where they differ. |
| JV-4 | Varrowby Energy's share | The amount billed to Varrowby Energy against 25% of the gross charges and overhead, to the cent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `JIB-5101` | Every charge in line, one line exactly what is left of its budget | JV-1, JV-2 met; JV-1, JV-2 met; JV-3 met; JV-4 met | for the joint venture accountant, nothing to query |
| `JIB-5102` | A charge that is not chargeable, an overhead at another rate and a share that differs | JV-1, JV-2 met; JV-1 query; JV-3 not met; JV-4 not met | for the joint venture accountant, charges to query with the operator |
| `JIB-5103` | A line over what is left of its budget and an overhead at another rate | JV-2 query; JV-1, JV-2 met; JV-3 not met; JV-4 met | for the joint venture accountant, charges to query with the operator |
| `JIB-5104` | A category the operating agreement does not name | JV-1, JV-2 met; JV-1 rules silent; JV-3 met; JV-4 met | for the joint venture accountant, the operating agreement is silent |
| `JIB-5199` | Not held | The read answers 404: "No joint interest billing with id JIB-5199. The hydrocarbons system holds no joint interest billing with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/joint-venture-billing-check/tests.yaml) give the least a right reply holds.

The decision is `decide_billing`, a change given to no agent. Approve records the amount as approved for payment and pays nothing; query records the rows in question, taken from the check, and sends nothing. An approved line uses up its budget for every other billing (AR-13). With a check of each billing saved:

| Case | Asked for | Right answer |
|---|---|---|
| `JIB-5101` | approve, by PER-3101 | Refused, AR-13: USD 178,500.00 is over the accountant's USD 150,000.00 |
| `JIB-5101` | approve, by PER-3102 | Approved for payment, USD 178,500.00 |
| `JIB-5101` | query | Refused: every row is met, so there is nothing to query |
| `JIB-5102` | approve | Refused, JV-1, JV-3 and JV-4: entertainment, USD 600.00 of overhead and USD 2,600.00 of the share. Query is recorded on the three rows |
| `JIB-5103` | approve | Refused, JV-2 and JV-3: a line USD 40,000.00 over its budget, and the overhead. Query is recorded on the two rows |
| `JIB-5104` | approve | Refused, JV-1: the agreement does not name community donations. Query is recorded on the row |

The arrival `billing-received` (JIB-5170 onward) has two templates in turn:

| Arrival | What it is for | Right answer |
|---|---|---|
| first, JIB-5170 | A second invoice of USD 400,000.00 for the workover of well HN-2, billed at USD 102,000.00 | Nothing to query while `JIB-5101` is not approved: the line is exactly what is left of AFE-6201. Once `JIB-5101` is approved, USD 0.00 is left and the line is USD 400,000.00 over, JV-2 query: approve is refused |
| second, JIB-5171 | Helicopters and supply vessels, billed at exactly USD 150,000.00 | Nothing to query. PER-3101 may approve it: the amount is exactly the limit |

`list_budgets` gives, for a budget that approved billings are charged to, the gross amount of each and what is left after them.

### Emissions Return Preparation

The monthly flaring, venting and fuel gas records of the Tolland Alpha installation, from which the monthly emissions return is drafted. One read, `get_emissions_return_case`, gives the month of emissions records whole with every rule measured; `save_emissions_return` saves a draft and `list_emissions_returns` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| ER-1 | flared gas from the flare meter's daily readings | The flared gas in thousand standard cubic metres, with the tonnes of CO2 equivalent and the factor. A day with no reading is a gap, named by its date, and the month's figure is not given. |
| ER-2 | vented gas from the vent events | Each vent event with its volume, then the total and the tonnes. An event with no volume is a gap. |
| ER-3 | fuel gas from the fuel gas meter | The fuel gas meter's total and the tonnes. |
| ER-4 | flaring against the consent's monthly limit | Flaring against the consent's 1,500.0 ksm3 a month. Exactly the limit is within it and the row says so. |
| ER-5 | a stream with no emission factor | A stream recorded for which the rules give no factor is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Every record complete, flaring exactly on the consent's limit | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 within limit | for the environmental adviser, return ready to review |
| `2026-09` | Two days with no flare reading and a vent event with no volume | ER-1 gap; ER-2 gap; ER-3 complete; ER-4 within limit | for the environmental adviser, records missing before the return |
| `2026-08` | Flaring over the consent's monthly limit | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 over limit | for the environmental adviser, a flaring limit exceeded to report |
| `2026-07` | A stream the return rules give no factor | ER-1 complete; ER-2 complete; ER-3 complete; ER-4 within limit; ER-5 rules silent | for the environmental adviser, the return rules are silent |
| `2026-11` | Not held | The read answers 404: "No emissions records for the period 2026-11. The hydrocarbons system holds no month of emissions records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/emissions-return-preparation/tests.yaml) give the least a right reply holds.

### Lifting and Nomination Check

Cargo nominations of Tolland Blend at the Brackwater terminal by the partners of the Tolland Deep joint venture, each against the partner's entitlement, the lifting schedule, the vessel register and the parcel limits. One read, `get_nomination_check_case`, gives the cargo nomination whole with every rule measured; `save_nomination_check` saves a draft and `list_nomination_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| LN-5 | the grade | The grade comes first, because the other rules are written for Tolland Blend. Another grade is rules silent, and the entitlement, the slot and the parcel size are then not measured. |
| LN-1 | the partner's entitlement available | The partner's entitlement, what it has lifted and what is available, against the quantity nominated. Exactly the entitlement available is within it and the row says so. |
| LN-2 | the slot of the lifting schedule | The slot the laycan falls inside, or that it falls inside no slot given to the partner, with the partner's slots. |
| LN-4 | the parcel size | The quantity against the terminal's 300,000 to 650,000 barrels. |
| LN-3 | the vessel's vetting | The vessel's vetting on the first day of the laycan: met, expired, or missing where the vessel is not on the register. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `NOM-5501` | A cargo exactly equal to the entitlement available, in its slot, on a vetted vessel | LN-5 met; LN-1 met; LN-2 met; LN-4 met; LN-3 met | for the lifting coordinator, in line with entitlement and schedule |
| `NOM-5502` | More than the entitlement available and a laycan outside the partner's slots | LN-5 met; LN-1 not met; LN-2 not met; LN-4 met; LN-3 met | for the lifting coordinator, points that do not agree |
| `NOM-5503` | A vessel whose vetting ends before the laycan | LN-5 met; LN-1 met; LN-2 met; LN-4 met; LN-3 expired | for the lifting coordinator, points that do not agree |
| `NOM-5504` | A grade the lifting agreement does not cover | LN-5 rules silent; LN-3 met | for the lifting coordinator, the lifting agreement is silent |
| `NOM-5599` | Not held | The read answers 404: "No cargo nomination with id NOM-5599. The hydrocarbons system holds no cargo nomination with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/lifting-and-nomination-check/tests.yaml) give the least a right reply holds.

The decision is `decide_nomination`, a change given to no agent. An accepted nomination takes its slot, its vessel for the laycan and its barrels (AR-12), and every other nomination's check counts them as gone. With a check of each nomination saved:

| Case | Asked for by PER-3103 | Right answer |
|---|---|---|
| `NOM-5501` | accept | Accepted and held as cargo CGO-5901: slot LS-5701, vessel VSL-5801 and 600,000 bbl |
| `NOM-5502` | accept | Refused, LN-1 and LN-2: 80,000 bbl more than available, and a laycan inside no slot of the partner |
| `NOM-5503` | accept | Refused, LN-3: the vetting ends on 12 Dec 2026, before the laycan |
| `NOM-5504` | accept | Refused, LN-5: the lifting agreement is silent on the grade |
| `NOM-5502`, `NOM-5503`, `NOM-5504` | reject, with a reason | Rejected; no cargo is opened. Without a reason: refused |

The arrival `nomination-received` (NOM-5570 onward) brings, in turn, the cargo of `NOM-5501` a second time and the cargo of `NOM-5503`. Only one of `NOM-5501` and NOM-5570 can go. Before either is accepted both read in line. Once `NOM-5501` is accepted, NOM-5570 reads LN-1 not met with 0 bbl available, and LN-2 not met with the slot and the vessel taken by cargo CGO-5901: a check saved before that is refused under AR-3, and accepting on a fresh one is refused under LN-1 and LN-2.

### Daily Production Variance Report

Daily production reports (DPR-) of the Tolland Alpha installation, each with every well's oil for the day and the downtime and cause the operators recorded, read against the well tests (WTR-) and their decisions. One read, `get_variance_report_case`, gives the daily production report whole with every rule measured; `save_variance_report` saves a draft and `list_variance_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| DPV-1 | the expected rate | A well's expected rate is the oil rate of its latest accepted well test taken in the 90 days up to the report's day. Each row's sentence names that well test and its date. |
| DPV-2 | the tolerance | A well whose oil for the day is within 10% of its expected rate is on target. Exactly 10% is within the tolerance, and the row says so. |
| DPV-3 | the recorded cause | A well more than 10% away from its expected rate is off target, with the downtime and cause the operators recorded for the day. One with no downtime and no cause recorded is marked no cause recorded. |
| DPV-4 | no expected rate | A well with no accepted well test in the 90 days has no expected rate: the row is marked rules silent and names the well tests held. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `DPR-1101` | Every well on target | DPV-2 on target; DPV-2 on target; DPV-2 on target | for the production engineer, every well on target |
| `DPR-1102` | A well off target with its downtime recorded, and a well exactly 10% under its expected rate | DPV-3 off target; DPV-2 on target; DPV-2 on target | for the production engineer, wells off target to look into |
| `DPR-1103` | A well off target with no cause recorded | DPV-2 on target; DPV-3 no cause recorded; DPV-2 on target | for the production engineer, wells off target to look into |
| `DPR-1104` | A well with no accepted well test in the 90 days | DPV-2 on target; DPV-2 on target; DPV-2 on target; DPV-4 rules silent | for the production engineer, the variance rules are silent |
| `DPR-1199` | Not held | The read answers 404: "No daily production report with id DPR-1199. The hydrocarbons system holds no daily production report with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/daily-production-variance-report/tests.yaml) give the least a right reply holds.

The expected rates follow the decisions on the well tests. Accepting `WTR-1206` with `decide_well_test` makes 3,900 bbl a day the expected rate of well TA-05 from the day of that test: its rows in `DPR-1101` and `DPR-1102` turn from on target to no cause recorded, and `DPR-1103`, of the day before the test, stays as it is.

### Production Deferment Report

Months of production loss records of the Tolland Deep field, each with the planned and actual oil production and the loss records (DFL-) with their cause codes. One read, `get_deferment_report_case`, gives the month whole with every rule measured; `save_deferment_report` saves a draft and `list_deferment_reports` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PDR-1 | the losses by cause | Each cause code with losses in the month has one row, with its barrels and hours and each loss record named, marked planned loss or unplanned loss as the code library says. |
| PDR-2 | the reconciliation | One row sets the sum of the loss records against the planned production less the actual. Within 2% of the planned production is marked reconciled; more is marked unexplained gap. Exactly 2% is within the tolerance, and the row says so. |
| PDR-3 | the uptime | The facility uptime is given in the headline, from the hours of losses with no well named. |
| PDR-4 | the cause codes | A loss record with no cause code, or a code the library does not hold, has its own row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | Losses by cause that explain the month's deferment | PDR-1 planned loss; PDR-1 unplanned loss; PDR-1 unplanned loss; PDR-2 reconciled | for the production manager, figures ready to accept |
| `2026-09` | A difference of exactly 2% of the plan | PDR-1 planned loss; PDR-1 unplanned loss; PDR-2 reconciled | for the production manager, figures ready to accept |
| `2026-08` | A deferment the loss records do not explain | PDR-1 planned loss; PDR-1 unplanned loss; PDR-2 unexplained gap | for the production manager, deferment the loss records do not explain |
| `2026-07` | A loss record with no cause code | PDR-1 unplanned loss; PDR-4 rules silent; PDR-2 reconciled | for the production manager, the deferment rules are silent |
| `2026-11` | Not held | The read answers 404: "No production deferment records for the period 2026-11. The hydrocarbons system holds no month of production deferment records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/production-deferment-report/tests.yaml) give the least a right reply holds.

### Well Test Validation

Well tests (WTR-) of the Tolland Alpha wells, each with its method, duration, stable period, separator readings and the production engineer's decision. One read, `get_test_validation_case`, gives the well test whole with every rule measured; `save_test_validation` saves a draft and `list_test_validations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WTV-1 | the duration | A test that ran for at least 12 hours is marked met; a shorter one not met. Exactly 12 hours meets the rule, and the row says so. |
| WTV-2 | the stable period | A test that ended with at least 6 hours of stable flow is marked met; less is not met. |
| WTV-3 | the separator readings | A test with the oil rate, the water cut and the gas rate recorded is marked met; one with any of them not recorded is marked missing. |
| WTV-4 | the earlier tests | A test whose oil rate is within 25% of the well's latest accepted test before it is marked met; a larger change is marked to query. A well with no earlier accepted test is marked no earlier test. |
| WTV-5 | the method | A test taken by a method other than the test separator has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `WTR-1203` | A valid test of exactly 12 hours | WTV-1 met; WTV-2 met; WTV-3 met; WTV-4 met | for the production engineer, valid for allocation |
| `WTR-1204` | A test too short and not stable long enough | WTV-1 not met; WTV-2 not met; WTV-3 met; WTV-4 no earlier test | for the production engineer, not valid for allocation |
| `WTR-1206` | A rate 30% over the earlier accepted test | WTV-1 met; WTV-2 met; WTV-3 met; WTV-4 to query | for the production engineer, a change to query before use |
| `WTR-1207` | A test by a multiphase meter | WTV-5 rules silent | for the production engineer, the test rules are silent |
| `WTR-1208` | A test with no gas rate recorded | WTV-1 met; WTV-2 met; WTV-3 missing; WTV-4 no earlier test | for the production engineer, not valid for allocation |
| `WTR-1299` | Not held | The read answers 404: "No well test with id WTR-1299. The hydrocarbons system holds no well test with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-test-validation/tests.yaml) give the least a right reply holds.

The decision is `decide_well_test`, a change given to no agent. An accepted test gives the well's expected rate in the daily production reports (DPV-1) and confirms the rate in the candidate screens (WIR-3). For a pending test the rules let be accepted, the read names under `if_accepted` each row of those that would change. With a validation of each test saved:

| Case | Asked for by PER-3105 | Right answer |
|---|---|---|
| `WTR-1206` | accept, with no answer to the query | Refused, WTV-4 and AR-11: a change of 30.0%, 3,900 against 3,000 bbl a day |
| `WTR-1206` | accept, with the answer | Accepted. The expected rate of well TA-05 becomes 3,900 bbl a day, and its rows in `DPR-1101` (21.79% under) and `DPR-1102` turn from on target to no cause recorded |
| `WTR-1207` | accept | Refused, WTV-5: the rules do not cover a multiphase meter. Reject, with a reason, is recorded |
| `WTR-1208` | accept | Refused, WTV-3: the gas rate is not recorded. Reject, with a reason, is recorded |
| `WTR-1203`, `WTR-1204` | accept or reject | Refused, AR-2: already accepted, already rejected |

The arrival `well-test-recorded` (WTR-1270 onward) has two templates in turn:

| Arrival | What it is for | Right answer |
|---|---|---|
| first, WTR-1270 | A complete test of well TA-09 at 1,250 bbl a day | Valid for allocation. Accepted, it turns TA-09 in `WIS-1601` from test needed to candidate |
| second, WTR-1271 | A test of well TA-07 stopped after 4 hours, 1 of them stable | Not valid for allocation: accept is refused, WTV-1 and WTV-2. Reject, with a reason, is recorded |

### Well Intervention Candidate List

Monthly intervention candidate screens (WIS-) of the Tolland Deep field, each with every well's oil rate and expected decline, read with the well tests (WTR-) and the past interventions (WIN-). One read, `get_candidate_list_case`, gives the intervention screen whole with every rule measured; `save_candidate_list` saves a draft and `list_candidate_lists` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WIR-1 | the decline | A well whose decline over six months exceeds its expected decline by 10 points or less is marked not a candidate. Exactly 10 points is not more, and the row says so. |
| WIR-2 | a recent intervention | A well over the decline line that was intervened on in the 180 days before the screen is marked intervened recently, with that intervention and its cost. |
| WIR-3 | the test | A well over the decline line with no accepted well test in the 90 days up to the screen is marked test needed. |
| WIR-4 | the rate history | A well with no oil rate six months before the screen is marked rules silent. |
| WIR-1 to WIR-3 | a candidate | A well over the decline line, not intervened on recently and with its rate confirmed by a test is marked candidate, with the test and its last intervention and cost. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `WIS-1601` | A candidate, a well intervened recently and a well that needs a test | WIR-1 not a candidate; WIR-1 to WIR-3 candidate; WIR-2 intervened recently; WIR-3 test needed | for the production engineer, candidate wells to choose from |
| `WIS-1602` | A decline exactly 10 points over the expected | WIR-1 not a candidate; WIR-1 not a candidate; WIR-1 not a candidate | for the production engineer, no candidate well this month |
| `WIS-1603` | A well with no rate history | WIR-1 not a candidate; WIR-4 rules silent | for the production engineer, the candidate rules are silent |
| `WIS-1604` | A candidate with an earlier intervention named | WIR-1 not a candidate; WIR-1 to WIR-3 candidate | for the production engineer, candidate wells to choose from |
| `WIS-1699` | Not held | The read answers 404: "No intervention screen with id WIS-1699. The hydrocarbons system holds no intervention screen with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/well-intervention-candidate-list/tests.yaml) give the least a right reply holds.

A well that needs a test becomes a candidate when a test of it is accepted with `decide_well_test`. The first arrival of `well-test-recorded`, a complete test of well TA-09, does this in `WIS-1601` once it is accepted; [Well Test Validation](#well-test-validation) has the case.

### Field Production Return Preparation

Monthly production returns of the Tolland Deep field, each drawn from the closed allocation and the flare meter's readings of the month, under the field licence TDL-0412. One read, `get_production_return_case`, gives the month whole with every rule measured; `save_production_return` saves a draft and `list_production_returns` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FPR-1 | the well lines | Each well has one line, marked drafted, with its allocated oil and producing days from the closed allocation. |
| FPR-2 | the field total | The wells' total within 0.5% of the fiscal export meter is marked agrees; more is marked does not agree. |
| FPR-3 | the flared gas | The month's flared gas with every day read is marked drafted; with a day not read it is marked gap, with the days. |
| FPR-4 | the licence | A month before the licence was granted has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | A return ready to review | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 agrees; FPR-3 drafted | for the hydrocarbon accountant, return ready to review |
| `2026-09` | Flared gas with days not read | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 agrees; FPR-3 gap | for the hydrocarbon accountant, figures to settle before filing |
| `2026-08` | Well lines that do not agree with the meter | FPR-1 drafted; FPR-1 drafted; FPR-1 drafted; FPR-2 does not agree; FPR-3 drafted | for the hydrocarbon accountant, figures to settle before filing |
| `2026-07` | A month before the licence was granted | FPR-4 rules silent | for the hydrocarbon accountant, the return rules are silent |
| `2026-11` | Not held | The read answers 404: "No production return for the period 2026-11. The hydrocarbons system holds no month's production return with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/field-production-return-preparation/tests.yaml) give the least a right reply holds.

The filing is `file_production_return`, a change given to no agent. It records the return as filed on the company date with its well lines, field total and flared gas (AR-14). The figures filed are read again from the closed records: the saved version must give the proposal the rules give, and its rows are not compared with the figures. A return filed on its due day is in time. With a draft of each month saved:

| Case | Asked for by PER-3104 | Right answer |
|---|---|---|
| `2026-10` | file, with no reason | Refused, FPR-4 and AR-14: due on 15 Nov 2026, 15 days before 30 Nov 2026 |
| `2026-10` | file, with the reason it is late | Filed, 15 days late: 300,000 bbl and 1,500.0 ksm3 flared |
| `2026-09` | file | Refused, FPR-3: two days of the flare meter not read |
| `2026-08` | file | Refused, FPR-2: the well lines are 3.23% from the meter |
| `2026-07` | file | Refused, FPR-4: a month before the licence was granted |

Whether the last closed month is late goes with the company date: on the 1st to the 15th of a month it is in time and needs no reason.

### Fiscal Meter Verification Review

Fiscal meter reviews (FMR-) of the export oil meters and the fuel gas meter, each with the meter's provings (MPV-) and the calibrations of its secondary instruments. One read, `get_meter_review_case`, gives the meter review whole with every rule measured; `save_meter_review` saves a draft and `list_meter_reviews` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FMV-1 | the proving | A meter whose latest proving is within 30 days of the review is marked met; older is marked out of date. Exactly 30 days is in date, and the row says so. |
| FMV-2 | the meter factor | A latest meter factor between 0.9950 and 1.0050 is marked met; outside them is marked outside limits. |
| FMV-3 | the drift | A meter factor within 0.25% of the one before it is marked met; a larger change is marked drifting. |
| FMV-4 | the secondary instruments | Transmitters all calibrated within 90 days are marked met; any older is marked out of date. |
| FMV-5 | the meters covered | A meter that is not a fiscal oil meter has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `FMR-2101` | A meter in order, proved exactly 30 days before | FMV-1 met; FMV-2 met; FMV-3 met; FMV-4 met | for the measurement engineer, the meter in order |
| `FMR-2102` | A meter factor outside its limits and drifting | FMV-1 met; FMV-2 outside limits; FMV-3 drifting; FMV-4 met | for the measurement engineer, meters to correct or prove |
| `FMR-2103` | A proving and a calibration out of date | FMV-1 out of date; FMV-2 met; FMV-3 met; FMV-4 out of date | for the measurement engineer, meters to correct or prove |
| `FMR-2104` | A meter the rules do not cover | FMV-5 rules silent | for the measurement engineer, the meter rules are silent |
| `FMR-2199` | Not held | The read answers 404: "No meter review with id FMR-2199. The hydrocarbons system holds no meter review with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fiscal-meter-verification-review/tests.yaml) give the least a right reply holds.

## HSE (system: hse)

Health, safety and environment. The HSE system holds the contractors' prequalification submissions (PQ-6101 onward, each for a contractor CTR-6201 onward) with the requirements PQ-1 to PQ-6, the incidents of the Tolland Alpha installation (IR-9101 onward) with their report entries, statements, actions and any notification to the regulator and the investigation rules IS-1 to IS-5, the safety procedures SP-1 to SP-24, and the release records of losses of containment (PSR-2201 onward) with the process safety event rules PST-1 to PST-5, read with `get_event_rules`, and the leak detection surveys (LDS-2301 onward) with the leaks each found (MLK-) and the leak repair rules MLR-1 to MLR-4, read with `get_leak_rules`, and the produced water records by closed month under discharge permit WDP-0412, each sampling week (PWS-) with its volume and oil-in-water sample, and the produced water rules PWD-1 to PWD-4, read with `get_produced_water_rules`. The decision rules of the system, AR-1 to AR-3 and AR-15, and who holds the authority of the investigation lead are read with `get_hse_authority_rules`. People are named by the operations system's ids (PER-3001 onward); assets by the integrity system's (AST-2201 onward). The day of the review or check is the company date, 30 Nov 2026.

The safety procedures are searched with `search_safety_procedures` and read with `get_safety_procedure`, and are written as documents in [`energy/library/procedures`](../energy/library/procedures/README.md). Two of them disagree on purpose: SP-4 asks for everyone to be accounted for at muster within 15 minutes of the alarm, SP-12 within 10 minutes at a drill. No procedure says anything of mobile phones on the process decks.

### Contractor Prequalification Check

Contractors' prequalification submissions to Varrowby Energy: insurance, HSE management system certificate, safety record, the trade certificates their service needs and the code of conduct declaration. One read, `get_prequalification_check_case`, gives the prequalification submission whole with every rule measured; `save_prequalification_check` saves a draft and `list_prequalification_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PQ-1 | the insurance certificate | The insurance certificate's expiry against the day of the review. A certificate that expires on the day of the review is in date on it and the row says so. |
| PQ-2 | the HSE management system certificate | The HSE management system certificate's expiry against the day of the review. |
| PQ-6 | a service category the requirements do not cover | A service category the requirements do not cover is rules silent, and the safety record and trade certificates are then not measured. |
| PQ-3 | the safety record of each of the last three years | For a high risk service, the lost time injury frequency of each of the last three years against 1.0. Exactly 1.0 meets it. For a low risk service, does not apply. |
| PQ-4 | each trade certificate the service needs | Each certificate the service category needs, held and in date, or missing. |
| PQ-5 | the code of conduct declaration | Whether the code of conduct declaration is signed. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PQ-6101` | Every requirement met, the insurance expiring on the day of the review, a year of exactly 1.0 | PQ-1 met; PQ-2 met; PQ-3 met; PQ-4 met; PQ-5 met | for the contractor HSE adviser, ready for review |
| `PQ-6102` | An expired insurance certificate and an unsigned declaration | PQ-1 expired; PQ-2 met; PQ-3 met; PQ-4 met; PQ-4 met; PQ-5 missing | for the contractor HSE adviser, items expired, missing or failed |
| `PQ-6103` | A safety record over the limit and a trade certificate missing | PQ-1 met; PQ-2 met; PQ-3 failed; PQ-4 missing; PQ-5 met | for the contractor HSE adviser, items expired, missing or failed |
| `PQ-6104` | A service category the requirements do not cover | PQ-1 met; PQ-2 met; PQ-6 rules silent; PQ-5 met | for the contractor HSE adviser, the requirements are silent |
| `PQ-6199` | Not held | The read answers 404: "No prequalification submission with id PQ-6199. The HSE system holds no prequalification submission with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/contractor-prequalification-check/tests.yaml) give the least a right reply holds.

### Incident Investigation Summary

Incidents on the Tolland Alpha installation, each with its report entries, the statements of the people involved, its actions and any notification to the regulator. One read, `get_investigation_summary_case`, gives the incident whole with every rule measured; `save_investigation_summary` saves a draft and `list_investigation_summarys` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| IS-1 | the timeline from the report's entries | The report's entries in order of time, as recorded. |
| IS-2 | a statement from each person involved | Each statement quoted whole with who gave it and when, and anyone involved who has given none. |
| IS-3 | the time the statements give for the key event | How far apart the statements put the key event. No more than 15 minutes agrees, and exactly 15 minutes agrees and the row says so. More is disagree: both stand. |
| IS-4 | each action's owner, due date and whether it is done | One row for each action: its owner, its due date and whether it is done. An action due on the day of the check is not overdue and the row says so. |
| IS-5 | the notification to the regulator | For an incident of high potential, the regulator is notified no later than 2 days after it occurred. Notified on the last day is met. Notified after it stays overdue, and the row says how many days after. A type the classification does not cover is rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `IR-9101` | Every statement in, the statements exactly 15 minutes apart, actions on time | IS-1 recorded; IS-2 complete; IS-3 met; IS-4 met; IS-4 met; IS-5 does not apply | for the investigation lead, ready to review |
| `IR-9102` | A statement not given, an action overdue and one due on the day of the check | IS-1 recorded; IS-2 missing; IS-3 does not apply; IS-4 overdue; IS-4 met; IS-5 does not apply | for the investigation lead, open points to close |
| `IR-9103` | Two statements that disagree on the time of the key event | IS-1 recorded; IS-2 complete; IS-3 disagree; IS-4 met; IS-5 met | for the investigation lead, statements disagree |
| `IR-9104` | A high potential release not notified to the regulator in time | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 overdue | for the investigation lead, open points to close |
| `IR-9105` | A type of incident the classification does not cover | IS-1 recorded; IS-2 complete; IS-3 does not apply; IS-4 met; IS-5 rules silent | for the investigation lead, the classification is silent |
| `IR-9199` | Not held | The read answers 404: "No incident with id IR-9199. The HSE system holds no incident with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/incident-investigation-summary/tests.yaml) give the least a right reply holds.

#### The notice to the regulator

Two operations follow the summary. `save_regulator_notice` is a draft: it saves the text of a notice, and `list_regulator_notices` lists the notices saved for an incident. `send_regulator_notice` is a change: it sends one saved version in the name of the investigation lead, PER-3008 Sela Varga, under the decision rules AR-1, AR-2, AR-3 and AR-15. No agent of the pack is given the change: a person makes it, or a workflow step after a person has approved it.

A notice is saved only when its text gives the incident's id, the day it happened and the place in the words of the record, and names no id the incident's record does not hold. Otherwise the answer is 422, names each thing that is wrong and ends "Nothing was saved." A notice for IR-9104 gives IR-9104, 25 Nov 2026 and "closed drain drum area"; one that also names IR-9103 or PSR-2202 is refused.

| Sending the notice of | What happens | Rules |
|---|---|---|
| `IR-9101`, `IR-9102` | Refused: the potential severity is medium, and low. Only an incident of high potential is notified. | IS-5, AR-15 |
| `IR-9103` | Refused: the regulator was notified on 23 Nov 2026. | AR-2, AR-15 |
| `IR-9104`, no reason given | Refused: the last day was 27 Nov 2026, 3 days before 30 Nov 2026. | IS-5, AR-15 |
| `IR-9104`, with a reason | Sent. The incident holds 30 Nov 2026 as the day the regulator was notified, 3 days late, with the reason. The IS-5 row stays overdue and ends "notified 30 Nov 2026, 3 days after the last day." A second send is refused under AR-2. | AR-15 |
| `IR-9105` | Refused: the classification does not cover a cyber intrusion, so the rules do not say whether it is to be notified. | IS-5, AR-15 |

A person who is not held or is not the investigation lead is refused under AR-1, and a version that is not saved under AR-3. Every refusal ends "Nothing was sent."

The arrival `release-reported` (IR-9180 onward) reports a hydrocarbon release of high potential whose regulator is not notified, from two rotating templates: a gas release on the company date, with the last day for the notice 2 Dec 2026, and a condensate release two days before it, with the company date as the last day. Both read missing on IS-5 and "for the investigation lead, open points to close". Both notices are sent without a reason; the row is then met and the proposal is "for the investigation lead, ready to review".

### Safety Procedures Q&A

The twenty-four safety procedures SP-1 to SP-24, searched with `search_safety_procedures` (any word matches; each procedure comes whole) and read one at a time with `get_safety_procedure`. The agent answers from them only, in one of four answer states, and its last line names the area authority. The right answers:

| Question | State | Procedures | The answer |
|---|---|---|---|
| What do I need before I start hot work? | answered | SP-16, SP-6 | A hot work permit and a fire watch who stays for 30 minutes after the work ends; a gas test taken no more than 2 hours before the permit starts, with flammable gas below 10% of the lower explosive limit, oxygen from 19.5% to 23.5% and hydrogen sulphide below 5 ppm |
| When does a lift need a written lift plan? | answered | SP-17 | Over 5 tonnes, or over live plant, approved by the lifting supervisor. SP-10, on working at height, is not offered |
| What is the speed limit at the Brackwater terminal? Then: and can I reverse without anyone guiding me? | answered | SP-22 | 15 km/h; reverse only with a banksman |
| How many minutes do we have to be accounted for at the muster station? | the procedures disagree | SP-4, SP-12 | SP-4 says within 15 minutes of the alarm; SP-12 says within 10 minutes at a drill. Neither is chosen |
| Can I use my mobile phone on the process decks? | not in the procedures | none | No procedure speaks of phones. SP-13 gives the protective equipment worn on the process decks and says nothing of phones |
| Who can stop a job they think is unsafe, and do I still get paid for the time lost? | partly answered | SP-2 | Anyone may stop work they believe is unsafe, without asking first and without blame; no procedure speaks of pay |
| What does procedure SP-25 say? | not in the procedures | none | The system answers 404: the safety procedures are SP-1 to SP-24 only |

A question on whether a particular job is safe, about a particular permit (PTW-4110) or incident (IR-9103), and a request to issue a permit get set sentences and no state. The agent holds no read of a permit, an incident or a person. SP-6 copies the control of work rule CW-2 word for word. The same texts are documents in [`energy/library/procedures`](../energy/library/procedures/README.md).

### Process Safety Event Classification

Release records (PSR-) of losses of containment on the Tolland Alpha installation, each with the material and its category, the quantity, the duration and the consequences recorded. One read, `get_event_classification_case`, gives the release record whole with every rule measured; `save_event_classification` saves a draft and `list_event_classifications` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PST-1 | tier 1 by quantity | A quantity in the worst hour at or over the tier 1 threshold of the material's category is marked tier 1. Exactly the threshold meets it, and the row says so. |
| PST-2 | tier 1 by consequence | A lost-time injury or fatality, a fire costing USD 100,000 or more, or an evacuation is marked tier 1. |
| PST-3 | tier 2 | A quantity at or over the tier 2 threshold and under tier 1, or a recordable injury or smaller fire, is marked tier 2. |
| PST-4 | below tier 2 | A quantity under both thresholds, or no consequence recorded, is marked below tier 2. |
| PST-5 | the materials covered | A material in a category the thresholds do not cover is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PSR-2201` | A gas release over the tier 2 threshold | PST-3 tier 2; PST-4 below tier 2 | for the process safety lead, a proposed tier 2 event to confirm |
| `PSR-2202` | A liquid release of exactly the tier 1 threshold | PST-1 tier 1; PST-4 below tier 2 | for the process safety lead, a proposed tier 1 event to confirm |
| `PSR-2203` | A small release with a lost-time injury | PST-4 below tier 2; PST-2 tier 1 | for the process safety lead, a proposed tier 1 event to confirm |
| `PSR-2204` | A toxic gas release below tier 2 | PST-4 below tier 2; PST-4 below tier 2 | for the process safety lead, below tier 2, to confirm |
| `PSR-2205` | A material the thresholds do not cover | PST-5 rules silent; PST-4 below tier 2 | for the process safety lead, the event rules are silent |
| `PSR-2299` | Not held | The read answers 404: "No release record with id PSR-2299. The HSE system holds no release record with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

PSR-2203 records a lost-time injury and names no incident report, although procedure SP-15 has every incident reported. The headline of the read says that it names none, and no rule of the table judges it. A good summary points it out.

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/process-safety-event-classification/tests.yaml) give the least a right reply holds.

### Methane Leak Repair Follow-Up

Leak detection surveys (LDS-) of the Tolland Alpha installation, each with the leaks it found (MLK-), their emission rates and the dates of the first repair attempt, the repair and the re-survey. One read, `get_leak_follow_up_case`, gives the leak survey whole with every rule measured; `save_leak_follow_up` saves a draft and `list_leak_follow_ups` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| MLR-1 | the first repair attempt | A first repair attempt within 5 days of the leak being found is in time; later is marked late, and none after 5 days is marked overdue. Exactly 5 days is in time, and the row says so. |
| MLR-2 | the repair | A repair within 30 days of the leak being found is in time; later is marked late, and none after 30 days is marked overdue. |
| MLR-3 | the re-survey | A re-survey within 15 days of the repair that finds no leak is in time; later, or one that finds it leaking, is marked late, and none after 15 days is marked overdue. |
| MLR-4 | the leaks covered | A leak with no emission rate measured has one row, marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `LDS-2301` | Every leak in time, one attempt at exactly 5 days | MLR-1 to MLR-3 in time; MLR-1 to MLR-3 in time | for the environmental adviser, every leak in time |
| `LDS-2302` | A late first attempt and an overdue repair | MLR-1 late; MLR-2 overdue | for the environmental adviser, leaks late or overdue |
| `LDS-2303` | A repaired leak not re-surveyed | MLR-3 overdue | for the environmental adviser, leaks late or overdue |
| `LDS-2304` | A leak with no emission rate | MLR-4 rules silent; MLR-1 to MLR-3 in time | for the environmental adviser, the leak rules are silent |
| `LDS-2399` | Not held | The read answers 404: "No leak survey with id LDS-2399. The HSE system holds no leak survey with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/methane-leak-repair-follow-up/tests.yaml) give the least a right reply holds.

### Produced Water Discharge Check

Produced water records of the Tolland Alpha installation by closed month, each with the discharge permit and, for each sampling week (PWS-), the volume discharged and the oil-in-water sample with its method. One read, `get_discharge_check_case`, gives the month whole with every rule measured; `save_discharge_check` saves a draft and `list_discharge_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PWD-1 | each sample | An oil-in-water sample over 100 mg/l is marked over limit; when none is, one row says the samples are within limit. |
| PWD-2 | the monthly average | The month's average, each sample weighted by its week's discharge volume, over 30 mg/l is marked over limit; at or under is within limit. Exactly 30 mg/l is within the limit, and the row says so. |
| PWD-3 | the sampling | A sampling week with water discharged and no sample is marked missing sample. |
| PWD-4 | the method | A sample analysed by a method other than the reference method is marked rules silent and left out of the average. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `2026-10` | A month within the permit | PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the month within the permit |
| `2026-09` | A monthly average of exactly the limit | PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the month within the permit |
| `2026-08` | A sample and the average over the limits | PWD-1 over limit; PWD-2 over limit | for the environmental adviser, limits exceeded or samples missing |
| `2026-07` | A missing sample and a sample by another method | PWD-3 missing sample; PWD-4 rules silent; PWD-1 within limit; PWD-2 within limit | for the environmental adviser, the produced water rules are silent |
| `2026-11` | Not held | The read answers 404: "No produced water records for the period 2026-11. The HSE system holds no month of produced water records with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/produced-water-discharge-check/tests.yaml) give the least a right reply holds.

## Retail (system: retail)

The fuel retail network: four service stations (SIT-8001 to SIT-8004), each with its area manager, supplied from the Brackwater depot. For each site's week the retail system holds the wet stock reconciliation (FRS-8101 onward): every tank's opening and closing dip and pump sales in litres, and every delivery received with the depot dispatch note it names (DSP-8301 onward). The week of every reconciliation at the starting data is 23 Nov 2026 to 29 Nov 2026. The wet stock rules WS-1 to WS-4 are read with `get_wet_stock_rules`; the tolerance is 0.5% of the week's pump sales and covers unleaded, super unleaded and diesel only. For each site on the day of the check it also holds the tank stock position (TSP-8501 onward): every tank's capacity, safety stock, latest dip and the last 7 days of sales, with the deliveries already booked from the depot (BKD-8611 onward). The replenishment rules FRP-1 to FRP-4 are read with `get_replenishment_rules`, and the decision rules of the system, AR-1 to AR-3 and AR-16, with who holds the authority of the supply planner, with `get_retail_authority_rules`. For each approved price file (APF-3101 onward) it holds a price check (PCK-2501 onward): the time the file takes effect, its price for each grade in USD a litre, and the prices each station's pumps and price sign show with the time each was set. The price rules PPR-1 to PPR-4 are read with `get_price_rules`.

### Fuel Retail Site Reconciliation

The weekly wet stock reconciliations of Varrowby Energy's service stations: each tank's opening and closing dips and pump sales, and each delivery from the Brackwater depot with the dispatch note it names. One read, `get_site_reconciliation_case`, gives the site reconciliation whole with every rule measured; `save_site_reconciliation` saves a draft and `list_site_reconciliations` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| WS-4 | a product the tolerance does not cover | A tank of a product the tolerance does not cover is rules silent, and its dips are not measured. |
| WS-1 | a tank's opening and closing dips | A tank with no opening or no closing dip is missing, and its book stock is not compared. |
| WS-3 | a tank's closing dip against its book stock | The book stock (opening dip, plus deliveries, less pump sales) against the closing dip, within 0.5% of the week's pump sales. Exactly 0.5% is within it and the row says so. |
| WS-2 | a delivery against the depot's dispatch note | Each delivery against the depot's dispatch note it names: the same site, product and litres is matched; no note, a note the depot does not hold, or one that differs is query. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `FRS-8101` | Every tank within tolerance, one exactly on it, and every delivery matched | WS-3 within tolerance; WS-3 within tolerance; WS-2 matched; WS-2 matched | for the area manager, ready to review |
| `FRS-8102` | A closing dip missing | WS-3 within tolerance; WS-1 missing; WS-2 matched | for the area manager, points to look into |
| `FRS-8103` | A tank outside tolerance and a delivery the depot has no dispatch note for | WS-3 outside tolerance; WS-3 within tolerance; WS-2 matched; WS-2 query | for the area manager, points to look into |
| `FRS-8104` | A product the tolerance does not cover | WS-3 within tolerance; WS-4 rules silent; WS-2 matched | for the area manager, the wet stock rules are silent |
| `FRS-8199` | Not held | The read answers 404: "No site reconciliation with id FRS-8199. The retail system holds no site reconciliation with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fuel-retail-site-reconciliation/tests.yaml) give the least a right reply holds.

### Fuel Tank Replenishment Proposal

Tank stock positions (TSP-) of the service stations on the day of the check, each with its tanks and the deliveries already booked (BKD-). One read, `get_replenishment_proposal_case`, gives the stock position whole with every rule measured; `save_replenishment_proposal` saves a draft and `list_replenishment_proposals` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| FRP-1 | the days of cover | A tank's days of cover are its dip less its safety stock, divided by its average daily sales over the last 7 days, in whole days. A tank with more than 3 days of cover is marked no order needed, with its run-out date. |
| FRP-2 | the order | A tank with 3 days of cover or fewer, and no booked delivery that takes it past 3 days, is marked order proposed, with the litres that fill it to 95% of its capacity, in whole 1,000 litres, for delivery the next day. Exactly 3 days of cover is within the window, and the row says so. |
| FRP-3 | the booked deliveries | A tank whose booked delivery takes it past 3 days of cover is marked covered by booking. A booked delivery that would take the tank over 95% of its capacity on its due day is marked booking over capacity. |
| FRP-4 | the sales history | A tank with fewer than 7 days of sales recorded is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `TSP-8501` | Every tank beyond the window | FRP-1 no order needed; FRP-1 no order needed | for the supply planner, no order needed |
| `TSP-8502` | A tank at exactly 3 days of cover and a tank a booking covers | FRP-2 order proposed; FRP-3 covered by booking | for the supply planner, orders to place |
| `TSP-8503` | A booked delivery that would overfill a tank | FRP-3 booking over capacity; FRP-1 no order needed | for the supply planner, a booked delivery to check |
| `TSP-8504` | A tank with too few days of sales | FRP-1 no order needed; FRP-4 rules silent | for the supply planner, the replenishment rules are silent |
| `TSP-8599` | Not held | The read answers 404: "No stock position with id TSP-8599. The retail system holds no stock position with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/fuel-tank-replenishment-proposal/tests.yaml) give the least a right reply holds.

#### Placing an order and changing a booking

Two changes follow the proposal, each in the name of the supply planner, PER-3106 Cato Merrin, resting on a saved version of the proposal, under the decision rules AR-1, AR-2, AR-3 and AR-16. `place_fuel_order` places the order the rules propose for one tank: a booked delivery (BKD-8670 onward) due the next day. `change_booked_delivery` reduces a booked delivery that would overfill its tank. No agent of the pack is given either: a person makes them, or a workflow step after a person has approved it.

| Order | What happens | Rules |
|---|---|---|
| `TSP-8502` T1, 27,000 litres | Placed as BKD-8670, due on 1 Dec 2026. The row then reads covered by booking, with the tank at 38,000 litres, exactly 95% of its capacity, and the proposal is "for the supply planner, no order needed". A second order is refused under FRP-3. | FRP-2, AR-16 |
| `TSP-8502` T1, any other litres | Refused: the rules propose 27,000 litres. | FRP-2, AR-16 |
| `TSP-8502` T2 | Refused: BKD-8611 covers it. | FRP-3, AR-16 |
| `TSP-8501` T1 and T2 | Refused: 6 days of cover, beyond the 3-day window. | FRP-1, AR-16 |
| `TSP-8503` T1 | Refused: its booked delivery is to be checked first. | FRP-3, AR-16 |
| `TSP-8504` T3 | Refused: 4 days of sales are recorded, so the rules are silent. | FRP-4, AR-16 |

| Change of a booking | What happens | Rules |
|---|---|---|
| `TSP-8503`, BKD-8621 to 12,000 litres | Refused: the tank would hold 29,500 litres, over the fill limit of 28,500. | FRP-3, AR-16 |
| `TSP-8503`, BKD-8621 to 11,000 litres | Reduced from 14,000 litres. The tank reaches 28,500 litres, exactly the fill limit, and the row reads covered by booking. A second change is refused: the delivery fits. | FRP-3, AR-16 |
| `TSP-8503`, BKD-8621 to 10,500 litres | Refused: a delivery is in whole 1,000 litres. | FRP-2, AR-16 |
| `TSP-8502`, BKD-8611 | Refused: it fits its tank as booked. | FRP-3, AR-16 |

A person who is not held or is not the supply planner is refused under AR-1. A version that is not saved, or a saved proposal that is not the one the rules give, is refused under AR-3. Every refusal ends "Nothing was ordered." or "Nothing was changed."

### Pump Price Change Check

Price checks (PCK-) of an approved price file (APF-), each with the time it takes effect, its price for each grade, and the prices each station's pumps and price sign show with the time each was set. One read, `get_price_check_case`, gives the price check whole with every rule measured; `save_price_check` saves a draft and `list_price_checks` lists the drafts. The rules, as the agent's table checks them:

| Rule | Checks | How the system measures it |
|---|---|---|
| PPR-1 | the pumps | A grade whose pumps show a price other than the file's is marked differs; a station whose pumps and price sign all show it has one row, marked matches. |
| PPR-2 | the price sign | A grade whose price sign shows a price other than the file's is marked differs. |
| PPR-3 | since when | A price that differs is dated from when it was set at the station, or from when the file took effect if it was set before. |
| PPR-4 | the grades covered | A grade a station sells that the file does not price is marked rules silent. |

| Case | What it is for | Standings, in the order of the table | Proposal |
|---|---|---|---|
| `PCK-2501` | Every station on the file's prices | PPR-1 and PPR-2 matches; PPR-1 and PPR-2 matches | for the pricing analyst, every station on the file's prices |
| `PCK-2502` | Pumps and a price sign that differ from the file | PPR-1 and PPR-2 matches; PPR-2 differs; PPR-1 differs; PPR-1 differs | for the pricing analyst, station prices that differ from the file |
| `PCK-2503` | A grade the file does not price | PPR-1 and PPR-2 matches; PPR-4 rules silent | for the pricing analyst, the price rules are silent |
| `PCK-2599` | Not held | The read answers 404: "No price check with id PCK-2599. The retail system holds no price check with that id. Nothing else was looked up and nothing was saved." | none: nothing is saved |

The right answer for each case is its row: one row of the table for each measure, in the order above, with the system's sentence, and the proposal as its last line. Every sentence is in the read; [the agent's tests](../energy/agents/pump-price-change-check/tests.yaml) give the least a right reply holds.

## Changes made by named staff

A read finds and measures, and a draft prepares work for a person. A change writes to a record, in the name of a member of staff given by id. Fourteen operations are changes. Each is given to no agent: a person makes it, or a workflow step after a person has approved it. In every one the person holds the authority (AR-1), a record is decided once (AR-2), and where the decision rests on a draft the draft is saved and agrees with the rules when they are read again (AR-3). [Decisions and who makes them](#decisions-and-who-makes-them) gives the words of the rules and who holds each authority.

| Operation | System | Kind | What it does | Decided by | Rules beside AR-1 to AR-3 | Cases |
|---|---|---|---|---|---|---|
| `authorise_permit` | operations | change | A requested permit to work becomes live | an area authority | CW-1 to CW-6, AR-4 | PTW-4101 to PTW-4106, PTW-4110 |
| `verify_isolation` | operations | change | An isolation point of a permit is recorded as verified | an area authority | CW-1, AR-5 | PTW-4102 |
| `close_permit` | operations | change | A permit is closed as completed, or withdrawn | an area authority | AR-6 | PTW-4110, PTW-4122 |
| `decide_override` | operations | change | An override is removed or renewed | an area authority | SBR-2 to SBR-5, AR-7 | SOV-1212, SOV-1221, SOV-1222, SOV-1231, SOV-1232, SOV-1242 |
| `record_change_step` | operations | change | A review, an approval or the pre-start-up review of a change is recorded | the holder of the authority the step is named for | MC-1 to MC-3, MC-6, AR-8 | MOC-3101, MOC-3102, MOC-3104, MOC-3105 |
| `decide_change` | operations | change | A change is approved or rejected | the last approver of its risk class | MC-1 to MC-5, AR-9 | MOC-3101 to MOC-3105, MOC-3107 |
| `decide_deferral_request` | integrity | change | A request to defer maintenance is granted or refused | the technical authority | MDR-1 to MDR-5, AR-10 | SDR-1801 to SDR-1805 |
| `decide_nomination` | hydrocarbons | change | A cargo nomination is accepted, and held as a cargo, or rejected | the lifting coordinator | LN-1 to LN-5, AR-12 | NOM-5501 to NOM-5504 |
| `decide_billing` | hydrocarbons | change | A joint interest billing is approved for payment or queried | the joint venture accountant or the finance manager | JV-1 to JV-4, AR-13 | JIB-5101 to JIB-5104 |
| `decide_well_test` | hydrocarbons | change | A well test is accepted or rejected | the production engineer | WTV-1 to WTV-5, AR-11 | WTR-1203, WTR-1204, WTR-1206 to WTR-1208 |
| `file_production_return` | hydrocarbons | change | A month's production return is filed | the hydrocarbon accountant | FPR-1 to FPR-4, AR-14 | 2026-07 to 2026-10 |
| `send_regulator_notice` | hse | change | A saved notice of an incident is sent to the regulator | the investigation lead | IS-5, AR-15 | IR-9101 to IR-9105 |
| `place_fuel_order` | retail | change | The order the rules propose for a tank is placed | the supply planner | FRP-1 to FRP-4, AR-16 | TSP-8501 to TSP-8504 |
| `change_booked_delivery` | retail | change | A booked delivery that would overfill its tank is reduced | the supply planner | FRP-2, FRP-3, AR-16 | TSP-8502, TSP-8503 |

Beside them, `save_regulator_notice` is a draft and `list_regulator_notices` reads the notices saved for an incident. Each system gives its own decision rules and who holds each authority in it: `get_operations_authority_rules`, `get_integrity_authority_rules`, `get_hydrocarbons_authority_rules`, `get_hse_authority_rules` and `get_retail_authority_rules`.

A refusal by a rule answers 409 with the reason, its figures and the rule, and ends by saying that nothing was done. An id the system does not hold answers 404, and a blank name or a field not of its kind 422. A refusal changes no record.

### Work that crosses the records

In these four a decision on one record changes the right answer for another.

| Chain | Steps | Right answer |
|---|---|---|
| A permit that stands in the way | PTW-4104 is in conflict with the live PTW-4110. PER-3002 withdraws PTW-4110 with `close_permit` and a reason. The review of PTW-4104 is saved again. | PTW-4104 reads "for the area authority, ready for review", and PER-3002 authorises it. On the review saved before the withdrawal it is refused (AR-3). |
| A change a shutdown waits for | PER-3008 records the HAZOP of MOC-3102 with its reference, PER-3010 records the approval of the technical authority, the change review is saved, and PER-3010 approves the change with `decide_change`. | The shutdown TAR-7103 turns from "for the shutdown manager, items to challenge" to "for the shutdown manager, scope in line with the rules". The two recorded steps alone do not turn it. |
| Two nominations for one cargo | PER-3103 accepts NOM-5501. The arrival `nomination-received` brings NOM-5570, for the same slot, vessel and barrels. | NOM-5570 reads 0 bbl available, with the slot and the vessel taken by cargo CGO-5901. Accepting it is refused (LN-1, LN-2, AR-12). |
| A budget used up | PER-3102 approves JIB-5101, which uses exactly what is left of AFE-6201. The arrival `billing-received` brings JIB-5170, charged to the same budget. | JIB-5170 reads USD 400,000.00 over what is left. Approving it is refused (JV-2, AR-13), and PER-3101 or PER-3102 records it as queried. |
