# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The telecom desks are the model. A decision on a desk records what a person decided; it operates no device, sends no notice, changes no bill, agrees no arrangement, approves no connection and files no return. No desk calls a change operation of the utility.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A life-support or priority customer shows a chip of its own.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Outage and field desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Outage | Outage Triage | The control room engineer | Accept the triage; send back |
| Customer notices | Customer Outage Notification | The duty manager | Approve the notices (recorded: the duty manager sends them); decline; send back |
| Switching plan | Switching Plan and Permit Review | The control engineer | Accept the review; return to the planner; send back |
| Outage review | Post-outage Review | The network operations manager | Accept for the review meeting; send back |
| Work order | Work Order Enrichment | The planner | Ready to schedule; a point to settle; send back |

## Customer care desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| High bill | High Bill Explanation | The care agent; billing staff where the records disagree | Send the letter (recorded: the care agent sends it); refer to billing; send back |
| Read exceptions | Meter Read Exception Review | The meter data team | Accept the actions; settle a record first; send back |
| Payment arrangement | Payment Arrangement Assessment | The care agent; the team leader outside the policy | Offer the options; refer to the team leader; no arrangement needed; send back |

Tariff and Service Q&A is answered in chat and has no desk.

## Assets and compliance desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Inspection round | Asset Condition Review | The asset manager | Accept the review; settle a record first; send back |
| Reliability return | Reliability Return Preparation | The regulatory manager | Ready to file (recorded: the manager files it); records missing; send back |
| Connection application | New Connection Application Check | The connections engineer | Complete; network study; back to the applicant; send back |
