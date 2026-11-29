# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The government desks are the model. A decision on a desk records what a clinician or officer decided; it accepts no referral, books nothing, discharges no one, sends no request, claim, bill or letter, assigns no code, grades no incident, passes no audit and grants no privilege. No desk calls a change operation of the organisation.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A patient with a safeguarding or vulnerability flag shows a chip of its own.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen. Nothing on a desk is clinical advice.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Patient access and flow desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Referral | Referral Triage | The referral coordinator; the grading clinician | Put to the clinician to grade (recorded: the clinician grades and accepts or returns the referral); book within the two week pathway; back to the referrer; send back |
| Waiting list | Waiting List Validation | The waiting list coordinator | Accept the actions (recorded: the coordinator books, writes or validates); settle a record first; send back |
| Discharge readiness | Discharge Readiness Review | The ward manager; the consultant decides discharge | Ready for the consultant (recorded: the consultant decides the discharge); criteria still open; send back |
| Capacity huddle | Capacity Huddle Summary | The site manager | Accept the summary for the huddle; settle a record first; send back |

## Revenue cycle desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Prior authorisation | Prior Authorisation Check | The authorisation officer | Ready to send (recorded: the officer sends the request to the payer); back to the clinic; not needed; send back |
| Claim denial | Claim Denial Review | The billing officer | Appeal; correct and resubmit; accept the adjustment (each recorded: the officer acts on the claim); send back |
| Coding query | Coding Query Review | The coding manager | Accept the review (recorded: the coding manager closes or chases the query); settle a record first; send back |
| Letter to a patient | Patient Bill Explanation | The billing team leader | Approve the letter (recorded: the team leader sends it); decline; send back |

## Quality and compliance desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Incident | Incident Report Review | The patient safety manager | Accept the review (recorded: the manager grades, holds the candour conversation or reports); settle a record first; send back |
| Audit sample | Clinical Audit Sample Check | The clinical audit lead | Accept the check (recorded: the lead reports the result); back to the ward; send back |
| Credentialing file | Credentialing and Privileges Check | The medical staffing officer; the credentials committee decides privileges | Put to the credentials committee (recorded: the committee decides); back to the practitioner; send back |

Patient and Staff Guide Q&A is answered in chat and has no desk.
