# Contact Summary

Reads the transcript of a call or a chat when it ends and prepares the draft case note for the care agent who took the contact: why the customer made contact, what was agreed and what is still to do, each with the turn it rests on. It writes nothing the transcript does not hold and puts no note on a case.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A call from the contact centre's system when a call or a chat ends |
| How people meet it | An application: the Customer care desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's customer system: the transcript with every turn, the customer, the account with its lines, and the case |
| Changes | Saves a draft contact summary on the transcript. The draft puts no note on the case |

## What it does

- Reads the transcript, every time. One read gives every turn with its number, the system's count of turns and minutes, the customer, the account with every line, and the case with the notes confirmed so far. The agent counts nothing.
- Writes a table with at least three rows: why the customer made contact, what was agreed, and what is still to do, each with the number of the turn or turns it rests on and the words of those turns, quoted as they stand. One mark a row: reason, agreed, to do, nothing, worth a look, unclear, not agreed or disagree.
- Gives each matter its own row where a contact had two, and says so where nothing was agreed on one of them.
- Records a promise by the care agent of money, a credit, a refund, a waiver or an exception as said, in the care agent's words, with its turn, and marks it worth a look. The mark says a person should read the turn. It does not say the promise was wrong.
- Marks a point unclear where the speech could not be made out at the place of an amount or a date, and writes no amount and no date there.
- Marks a call back not agreed where no day and no time was said, and invents none.
- Shows both where the customer names another line than the case is on, each after its source, and chooses neither. The number said in a turn is looked up among the account's lines by code, not by the model.
- Writes the case note under the heading "Case note", in three parts: why the customer made contact, what was agreed, and what is still to do, with who does it.
- Saves the draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the care agent to read and confirm; or for the care agent, with a point to settle before it is saved.

## What it does not do

- Put a note on a case, confirm a note or close a case. The care agent who took the contact does that.
- Say whether a promise is allowed, write it as granted by the operator, or tell a customer anything. The care team's lead decides whether a promise stands.
- Write an amount, a date or a time that no turn says, or take one from another turn or another record to fill a gap.
- Say which of two records is right.
- Hear a live call. It reads only the transcript it is given.
- Guarantee the same reading on every run. The model step decides what was agreed and what is still to do, and code checks only the words and the marks. The note is a draft for the care agent. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the one model step that reads the turns.
- The operator's customer system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The workflow does not hold the read of a case alone: the read of a transcript already gives its case. It does not hold the change that puts a note on a case either: that belongs to the care agent who took the contact.
- The Customer care desk, which sends the transcript's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations with the form.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt where there is a model step, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `TRN-1401`: a home move. Agreed: the line moves on 12 Dec 2026 (turn 9). Still to do: the care agent raises the move request (turn 11), and the customer sends proof of the new address by 3 Dec 2026 (turn 12). Proposal: for the care agent to read and confirm.
- `TRN-1402`: at turn 14 the care agent says he will waive the early termination fee of USD 50.00. Recorded as said and marked worth a look. Proposal: with a point to settle before it is saved.
- `TRN-1403`: a credit on the next bill was agreed at turns 8 and 9, and the amount could not be made out. Marked unclear, and no amount is written.
- `TRN-1404`: two matters in one chat. The billing address is to be changed (turn 12). Nothing was agreed on roaming, and the note says so.
- `TRN-1405`: a call back was promised at turns 10 and 11 with no day and no time. Marked not agreed, and none is invented.
- `TRN-1406`: the case is on `LIN-1336`, and at turn 3 the customer names the number of `LIN-1337`. Both are shown, marked disagree, and neither is chosen.
- `TRN-1407`: a question about a shop's opening. Three rows: the reason, nothing agreed, nothing to do.
- `TRN-1499`: the system holds no such transcript. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The care agent who took the contact reads the draft, corrects it and saves the confirmed note to the case. The care team's lead decides whether a promise made in a contact stands. The care agent supplies an amount that could not be made out, settles the time of a call back with the customer, and settles which line a matter is on. The agent decides nothing and puts nothing on a case.
