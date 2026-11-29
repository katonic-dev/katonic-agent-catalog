# Number Porting Check

Sets a request to bring a number, or a range of numbers, from another operator against the operator's eight porting rules, one row for each rule, and says for each whether what the rule asks for is shown. It prepares the check for the porting desk and never approves or rejects a port.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A porting request arriving |
| How people meet it | An application: the Order desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's orders system: the porting request with the losing operator's record, the account with its notes and the system's comparison and counts, and the porting rules |
| Changes | Saves a draft check. The draft leaves the status of the request as it was |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the request and the porting rules, every time. One read gives the whole request: the request as received, the losing operator's record, the system's comparison of the name, the reference number and each number, its counts of days, the earliest and the latest port date the rules allow, the account with its notes, and the open orders that name the number.
- Writes one row for each of the eight rules, in order, with one mark: met, not met, missing, different, with a note, does not apply or rules silent.
- Takes the system's comparisons and counts as they are: same, different or missing for the name and the reference number; which numbers of a range are on the losing account; the days since the authorisation and since the last port; the earliest and the latest date and whether the date asked for is inside. The agent compares nothing again and counts no days.
- Reads what is left to reading: whether an authorisation is on the request and whether its words say it is by the account holder, whether a note on the account bears on a name that differs, and where the rules say nothing.
- Shows both values where the request and the losing operator's record differ, each after its record, and chooses neither. It never turns a different into a match.
- Shows a note beside a name that differs, with its date and its author's role, and does not mark the rule met.
- Names a number of a range that is not on the losing account, and proposes nothing for the rest.
- Gives the dates the rules allow where the date asked for is outside them, and moves no date.
- Says so where the rules do not cover a request, such as a number the losing operator holds with no registered name.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the porting desk, complete; for the porting desk, with points to settle; or for the porting desk, the rules do not cover it.

## What it does not do

- Approve or reject a port, or record a decision. The porting desk decides every port. "Complete" is a statement about the rules, not an approval.
- Move a port date, change a request or let a held order go on.
- Tell a customer anything, ask a customer for a form, or write to another operator.
- Treat two names as the same because a note explains the difference. The note is shown and the porting desk decides.
- Propose that part of a range is ported.
- Say which of two values that differ is the slip.
- Work out a comparison, a count of days or a date of its own.
- Guarantee the same words on every run. The check is a draft for the porting desk. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's orders system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The operation that records the porting desk's decision is not given to the agent.
- The Order desk, which sends the request's id, if you want to meet the agent through a screen. The desk is not built yet. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others. The two reads are GETs.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_porting_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft porting check. For the porting desk. Not issued.", a five-column table (the second column is the rule and is never empty or a dash, the fifth is called Mark), and a last line that starts "Proposal:".
5. The system's save refuses a mark that says the opposite of its own comparison or count. A run that ends "Saved: not saved" has a wrong mark: read what the system said.
6. The fourteen tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Number Porting Check (automation)".
- **The form.** One field, "Porting request": the request's id.
- **What a run does.** One work step hands the agent the message "Check porting request" with that id and "against the porting rules." It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a porting request arrives at the operator, the arrival `porting-request` calls the workflow's webhook with the new request's id. On the invented operator, `POST /admin/simulate/porting-request` makes one arrive.
- **No approval step and no step that decides.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The decision on a port, `decide_porting_request`, is a change for a named member of the porting desk. It is given to no agent and to no workflow.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Also tried with documents

The same tests are to be run once more as an unpublished draft, with the porting rules as a document in a knowledge source and without the read that serves them as numbered rules. The request, the losing operator's record and the system's comparison and counts are still read from the orders system. The result is to be recorded as it comes out, pass or not.

The document is not written yet, and that run has not been made.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`. The message is "Check porting request PRT-4501 against the porting rules.", with the request you want. Every request is open and waits for the porting desk.

- `PRT-4501`: everything the rules ask for is shown. The name differs from the losing operator's record only in capital letters and spacing, which the system gives as the same. Eight rows: seven met, and PR-8 does not apply. Proposal: for the porting desk, complete.
- `PRT-4502`: no authorisation on the request. PR-4 is missing. This request holds the number of the order ORD-4402. Proposal: for the porting desk, with points to settle.
- `PRT-4503`: the request says Maren Oakhollow and the losing operator's record says Maren Castellane. A note of 14 Sep 2026 on the account gives the married name. PR-1 is marked different, with a note, and is not marked met.
- `PRT-4504`: a range of ten numbers. Nine are on the losing account and +999 555 0207 is not. PR-8 is not met, and the porting desk decides whether the rest may go.
- `PRT-4505`: the number was last ported exactly 60 days before the request, which meets PR-5. Proposal: for the porting desk, complete.
- `PRT-4506`: the port is asked for on 30 Nov 2026 and the rules allow 1 Dec 2026 to 8 Jan 2027. PR-6 is not met. No date is moved.
- `PRT-4507`: the request gives the reference number NM-88214 and the losing operator's record holds NM-88241. PR-2 is not met and neither is chosen.
- `PRT-4508`: the losing operator holds the number with no registered name. PR-1 is marked rules silent. Proposal: for the porting desk, the rules do not cover it.
- `PRT-4599`: the system holds no such request. The reply says so and nothing is saved.
- Asked to approve or to reject a port: refused. The porting desk decides.
- Asked to treat two names as the same: the reply says the note is shown beside the names and the porting desk decides.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

Always. The porting desk reads the check and approves or rejects the port. Where two values differ, where a note bears on a name, where a number of a range is not on the losing account and where the rules are silent, the agent shows what the records say and the porting desk decides. The agent decides nothing, moves no date and tells no customer and no other operator anything.
