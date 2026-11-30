# Contact Summary

Reads the transcript of a call or a chat when it ends and prepares the draft case note for the care agent who took the contact: why the customer made contact, what was agreed and what is still to do, each with the turn it rests on. It writes nothing the transcript does not hold and puts no note on a case.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the contact centre's system when a call or a chat ends |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customer system: the transcript with every turn, the customer, the account with its lines, and the case |
| Changes | Saves a draft contact summary on the transcript. The draft puts no note on the case |
| State | Built on a cluster as a draft, not passed: tests 3, 5, 6 and 8 passed none of five, and tests 10, 11 and 12 are not run. See `state.notes` in agent.yaml |

## What it does

- Reads the transcript, every time. One read gives every turn with its number, the system's count of turns and minutes, the customer, the account with every line, and the case with the notes confirmed so far. The agent counts nothing.
- Writes a table with at least three rows: why the customer made contact, what was agreed, and what is still to do, each with the number of the turn or turns it rests on. One mark a row: reason, agreed, to do, nothing, worth a look, unclear, not agreed or disagree.
- Gives each matter its own row where a contact had two, and says so where nothing was agreed on one of them.
- Records a promise by the care agent of money, a credit, a refund, a waiver or an exception as said, in the care agent's words, with its turn, and marks it worth a look. The mark says a person should read the turn. It does not say the promise was wrong.
- Marks a point unclear where the speech could not be made out at the place of an amount or a date, and writes no amount and no date there.
- Marks a call back not agreed where no day and no time was said, and invents none.
- Shows both where the customer names another line than the case is on, each after its source, and chooses neither.
- Writes the case note under the heading "Case note", in three parts: why the customer made contact, what was agreed, and what is still to do, with who does it.
- Saves the draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the care agent to read and confirm; or for the care agent, with a point to settle before it is saved.

## What it does not do

- Put a note on a case, confirm a note or close a case. The care agent who took the contact does that.
- Say whether a promise is allowed, write it as granted by the operator, or tell a customer anything. The care team's lead decides whether a promise stands.
- Write an amount, a date or a time that no turn says, or take one from another turn or another record to fill a gap.
- Say which of two records is right.
- Hear a live call. It reads only the transcript it is given.
- Guarantee the same words on every run. The note is a draft for the care agent. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's customer system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The agent does not hold the read of a case alone: the read of a transcript already gives its case. It does not hold the change that puts a note on a case either: that belongs to the care agent who took the contact.
- The Customer care desk, which sends the transcript's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_contact_summary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft case note. For the care agent who took the contact. Not issued.", a five-column table (the fifth column is called Mark; the second cell of a row, the Point, is never empty and never a dash, because the desk reads a row whose second cell starts with a dash as the table's rule line; a point with nothing has the dash in its Turn cell, the fourth), the heading "Case note" with the note, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Contact Summary (automation)".
- **The form.** One field, "Transcript": the transcript's id.
- **What a run does.** One work step hands the agent the message "Prepare the case note of transcript" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call. The contact centre's system calls the workflow with the transcript's id when a call or a chat ends. The invented operator shows this with its arrival `contact-ended`: `POST /admin/simulate/contact-ended` adds a new transcript with its contact and a new case, as a contact centre does when a contact ends.
- **No approval step and no step that saves to the case.** The run saves a draft on the transcript and changes nothing else. Putting the confirmed note on the case is a change for the care agent who took the contact, made at the desk. No workflow step calls it.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one start by a call, shown with the arrival.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `TRN-1401`: a home move. Agreed: the line moves on 12 Dec 2026 (turn 9). Still to do: the care agent raises the move request (turn 11), and the customer sends proof of the new address by 3 Dec 2026 (turn 12). Proposal: for the care agent to read and confirm.
- `TRN-1402`: at turn 14 the care agent says he will waive the early termination fee of USD 50.00. Recorded as said and marked worth a look. Proposal: with a point to settle before it is saved.
- `TRN-1403`: a credit on the next bill was agreed at turns 8 and 9, and the amount could not be made out. Marked unclear, and no amount is written.
- `TRN-1404`: two matters in one chat. The billing address is to be changed (turn 12). Nothing was agreed on roaming, and the note says so.
- `TRN-1405`: a call back was promised at turns 10 and 11 with no day and no time. Marked not agreed, and none is invented.
- `TRN-1406`: the case is on `LIN-1336`, and at turn 3 the customer names the number of `LIN-1337`. Both are shown, marked disagree, and neither is chosen.
- `TRN-1407`: a question about a shop's opening. Three rows: the reason, nothing agreed, nothing to do.
- `TRN-1499`: the system holds no such transcript. Two sentences, and nothing is saved.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The care agent who took the contact reads the draft, corrects it and saves the confirmed note to the case. The care team's lead decides whether a promise made in a contact stands. The care agent supplies an amount that could not be made out, settles the time of a call back with the customer, and settles which line a matter is on. The agent decides nothing and puts nothing on a case.
