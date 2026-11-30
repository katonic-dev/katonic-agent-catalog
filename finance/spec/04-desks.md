# The three desks

A desk is the shared case desk ([katonic-case-desk](https://github.com/katonic-dev/katonic-case-desk)) with a settings folder: `desk.config.json`, `cases.json`, `demo-replies.json` and a README. The logistics desks are the model. A decision on a desk records what a member of the finance team decided; it approves, posts, pays, changes bank details, writes off, extends credit and sends nothing. No desk calls a change operation of the company.

## What holds for every desk

- One queue, several kinds of work, each with its own agent; the message the desk sends is the agent's own test message.
- The case's own account beside the agent's draft; on a phone the draft comes first.
- Marks are coloured by meaning: a mark that is not a failure is never red with a cross, and a mark that is not a pass is never green with a tick. A control point shows a chip of its own, and the desk accuses no one.
- Four eyes: the person who entered a case cannot decide it.
- A register of every decision: case, kind, decision, who, when, the note.
- Dates as 27 Nov 2026, times as 14:05, no field name with an underscore, and "invented" on screen.
- Demo cases: the cases of the area file by their ids, with one case of each outcome and one the system does not hold.

## Payables desk (group 1)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Vendor invoice | Invoice Three-Way Match | The accounts payable officer | Approve for payment (recorded: the officer approves it in the payables system); back to the vendor; back to the requester; settle a record first; send back |
| Bank change request | Vendor Bank Change Check | The vendor master team lead | Accept the check (recorded: the lead changes or refuses the details); call back on the number on file; settle a record first; send back |
| Expense claim | Expense Claim Review | The expenses team lead | Approve the claim (recorded: the lead approves it); back to the claimant; settle a record first; send back |
| Payment run | Payment Run Review | The finance controller | Ready to release (recorded: the controller releases the run); clear the findings first; send back |

## Close and controls desk (group 2)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Journal | Journal Entry Review | The finance controller | Ready to post (recorded: the controller posts it); back to the preparer; settle a record first; send back |
| Bank reconciliation | Bank Reconciliation Exceptions | The treasury accountant | Accept the review (recorded: the accountant clears the items); settle a record first; send back |
| Intercompany | Intercompany Reconciliation | The group reporting accountant | Accept the reconciliation; settle a record first; send back |
| Close checklist | Month-End Close Checklist | The finance controller | Accept the checklist (recorded: the controller chases or locks); settle a record first; send back |

## Receivables and planning desk (group 3)

| Kind | Agent | Who decides | Decisions |
|---|---|---|---|
| Credit limit | Credit Limit Review | The credit controller | Accept the review (recorded: the controller sets the limit); settle a record first; send back |
| Collections list | Collections Prioritisation | The credit controller | Approve the letter (recorded: the controller sends it); decline; settle a record first; send back |
| Budget variance | Budget Variance Commentary | The finance business partner | Accept the commentary; follow up the unexplained part; send back |

Finance Policy Q&A is answered in chat and has no desk.
