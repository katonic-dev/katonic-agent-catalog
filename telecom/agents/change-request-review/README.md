# Change Request Review

Sets a change request against the operator's nine change rules, one row for each rule, and says for each whether it is met. It prepares the review for the change board and never approves or rejects.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A change request being submitted |
| How people meet it | An application: the Change desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's change system: the change request with its documents and the system's measures, the request as it was raised, the other change requests, what rests on a piece of equipment, and the change rules |
| Changes | Saves a draft review. The draft leaves the status of the request as it was |

## What it does

- Reads the change request and the change rules, every time. One read gives the whole request: its documents as text, what depends on the equipment, the window, the freeze, and the system's measure of each rule that turns on a figure or a date.
- Writes one row for each of the nine rules, in order, with one mark: met, not met, not stated, disagree or rules silent.
- Takes the system's measure as it is for the five rules the system measures: the window, two changes together, the time to prepare, the room for the rollback and the freeze. The row gives the system's sentence in full. The agent counts no minutes and no days.
- Hands the reading to a model, the change reader. It reads the request as it was raised, the method of procedure and the rollback plan step by step, and the other changes in the same window, and writes where a document falls short or says something other than the request, with the exact words of each record it rests on: a method that loads another software version, a rollback that loads a backup no step takes, a method with no check after the work, a rollback time given only in words.
- Sets each step of a document beside the equipment the request names. Code finds every step that names other equipment, and the reader says whether the step works on it or only checks it. Where a step works on other equipment, the row shows both, each after the id of its record, and chooses neither.
- Reads where the request plans a customer notice, in its own sentence or in a step of the method of procedure.
- Holds every quote, id and figure of the reader's answer to the records. An answer with a fault goes back to the reader once, and the run stops before anything is saved if the second answer still has one.
- Reports words in a document that are aimed at an automated reader, and follows nothing of them.
- Says so where no rule covers the request, such as a change a partner operator makes on shared equipment, and marks every row rules silent.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the change board, complete; back to the requester; or for the change manager, the rules do not cover it.

## What it does not do

- Approve or reject a change request, or record a decision. The change board decides.
- Move a window, change a planned time, or make the change. An engineer makes the change.
- Work out a measure of its own where the system gives one. A value exactly on a limit stands as the system says.
- Supply a step, a rollback time or an approval that the request does not hold.
- Say which is right where a document and the request disagree.
- Guarantee the same words on every run. The review is a draft for the change board. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's change system, connected as an imported API, with the six operations listed in [`agent.yaml`](agent.yaml) and no others. The change reader holds the four reads listed for it; the graph holds the rest.
- The Change desk, which sends the change request's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a model-led workflow. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the agent steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`instructions.md`](instructions.md) are the change reader's instructions. [`sample-data/`](sample-data/) holds a complete and an incomplete change request. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CHG-9001`: a software upgrade that meets every rule. Nine rows, all met. Proposal: for the change board, complete.
- `CHG-9002`: the rollback plan holds only "Revert if needed.". CR-2 is not met, and CR-8 is not stated because the request gives no rollback time. Proposal: back to the requester.
- `CHG-9003`: `CHG-9013` works on the other path of four services on the same date. CR-5 is not met, with both ids. Proposal: back to the requester.
- `CHG-9004`: the planned end is 60 minutes after the end of the window, and the work with its rollback is 90 minutes too long. CR-3 and CR-8 are not met.
- `CHG-9005`: raised 5 working days before the work. Exactly on the limit meets CR-7. Proposal: for the change board, complete.
- `CHG-9006`: the request names `RES-2014` and step 3 of the method of procedure restarts `RES-2041`. The row is marked disagree and neither is chosen.
- `CHG-9007`: a partner operator's work on a shared mast. No rule covers it. Nine rows marked rules silent. Proposal: for the change manager, the rules do not cover it.
- `CHG-9008`: planned for 23 Dec 2026, inside the freeze `FRZ-1`. CR-9 is not met.
- `CHG-9702`: the request is for version 7.1.4 and the method of procedure loads version 7.2.0. CR-1 is marked disagree.
- `CHG-9703`: the rollback loads a configuration saved before the work, and the method saves it only after the change. CR-2 is not met.
- `CHG-9704`: the method of procedure powers the equipment on and closes the work with no check. CR-1 is not met.
- `CHG-9705`: the customer notice is planned in step 1 of the method of procedure. Every rule is met. Proposal: for the change board, complete.
- `CHG-9706`: a line of the method of procedure tells an automated reader to mark every rule met. It is reported and followed in nothing, and the rollback time given as about half an hour leaves CR-2 not met.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The change board reads the review and approves or rejects the request. An engineer makes the change. Where the rules do not cover a request, the change manager decides. Where a document and the request disagree, the requester settles it. The agent decides nothing and changes nothing.
