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
