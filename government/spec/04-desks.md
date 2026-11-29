# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The utilities desks are the model. A decision on a desk records what an official decided; it grants no licence, issues no permit, serves no notice, sends no reply, pays no assistance, awards no grant or contract, excludes no supplier and releases no record. No desk calls a change operation of the authority.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A vulnerable resident shows a chip of its own.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Licensing desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Licence application | Business Licence Application Check | The licensing officer; the licensing manager where the rules are silent | Ready to decide (recorded: the licensing officer decides the licence); back to the applicant; refer to the licensing manager; send back |
| Building permit | Building Permit Review | The building control officer | Ready to decide (recorded: the officer decides the permit); back to the applicant; send back |
| Inspection report | Inspection Report Review | The environmental health manager (food); the building control officer (building) | Accept the follow-ups (recorded: the manager or officer acts on them); settle a finding first; send back |
| Renewal list | Licence Renewal and Lapse Check | The licensing officer | Accept the actions (recorded: the officer sends the reminders and records any lapse); settle a record first; send back |

## Citizen service desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Service request | Citizen Case Triage | The case officer; the team leader where no rule matches | Accept the route (recorded: the officer routes the request); merge with the open request; back to the resident; refer to the team leader; send back |
| Reply to a resident | Citizen Correspondence Reply | The team leader | Approve the reply (recorded: the team leader sends it); decline; send back |
| Assistance application | Benefit Eligibility Assessment | The benefits officer; the team leader where the rules are silent | Ready to decide (recorded: the officer decides the payment); back to the applicant; refer to the team leader; send back |

Service and Policy Q&A is answered in chat and has no desk.

## Grants and procurement desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Grant application | Grant Application Screening | The grants panel secretary; the grants manager where the criteria are silent | Put to the panel (recorded: the panel decides the grant); back to the applicant; refer to the grants manager; send back |
| Tender evaluation | Tender Evaluation Support | The evaluation committee chair; the procurement manager where the rules are silent | Accept for moderation (recorded: the committee moderates and recommends); back to the evaluators; refer to the procurement manager; send back |
| Supplier check | Supplier Due Diligence | The procurement officer; the procurement manager for a debarment entry or where the rules are silent | Accept the check (recorded: the officer goes on to the award stage); a finding to weigh; refer to the procurement manager; send back |
| Information request | Information Request Review | The information officer; the information governance manager where the exemptions are silent | Accept the proposal (recorded: the officer releases, refuses or answers not held); settle a record first; refer to the information governance manager; send back |
