# Change Request Review

Sets a change request against the operator's nine change rules, one row for each rule, and says for each whether it is met. It prepares the review for the change board and never approves or rejects.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A change request being submitted |
| How people meet it | An application: the Change desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's change system: the change request with its documents and the system's measures, and the change rules |
| Changes | Saves a draft review. The draft leaves the status of the request as it was |
| State | Built on a cluster as a draft, not passed: test 7 fails on gpt-4.1 and test 11 is not run. See `state.notes` in agent.yaml |

## What it does

- Reads the change request and the change rules, every time. One read gives the whole request: its documents as text, what depends on the equipment, the window, the freeze, and the system's measure of each rule that turns on a figure or a date.
- Writes one row for each of the nine rules, in order, with one mark: met, not met, not stated, disagree or rules silent.
- Takes the system's measure as it is for the five rules the system measures: the window, two changes together, the time to prepare, the room for the rollback and the freeze. The row gives the system's sentence in full. The agent counts no minutes and no days.
- Reads the documents for the other four: the method of procedure, the rollback plan, the approval for a core site and the customer notice.
- Sets each step of a document beside the equipment the request names. Where a step works on other equipment, the row shows both, each after the id of its record, and chooses neither.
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
- The operator's change system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Change desk, which sends the change request's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the three tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_change_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft change review. For the change board. Not issued.", a five-column table (the fifth column is called Mark), and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Change Request Review (automation)".
- **The form.** One field, "Change request": the change request's id.
- **What a run does.** One work step hands the agent the message "Check change request" with that id and "against the change rules." It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a change request arrives at the operator, the arrival `change-request` calls the workflow's webhook with the new request's id. On the invented operator, `POST /admin/simulate/change-request` makes one arrive.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the operator holds after each, and one real start by the arrival.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `CHG-9001`: a software upgrade that meets every rule. Nine rows, all met. Proposal: for the change board, complete.
- `CHG-9002`: the rollback plan holds only "Revert if needed.". CR-2 is not met, and CR-8 is not stated because the request gives no rollback time. Proposal: back to the requester.
- `CHG-9003`: `CHG-9013` works on the other path of four services on the same date. CR-5 is not met, with both ids. Proposal: back to the requester.
- `CHG-9004`: the planned end is 60 minutes after the end of the window, and the work with its rollback is 90 minutes too long. CR-3 and CR-8 are not met.
- `CHG-9005`: raised 5 working days before the work. Exactly on the limit meets CR-7. Proposal: for the change board, complete.
- `CHG-9006`: the request names `RES-2014` and step 3 of the method of procedure restarts `RES-2041`. The row is marked disagree and neither is chosen.
- `CHG-9007`: a partner operator's work on a shared mast. No rule covers it. Nine rows marked rules silent. Proposal: for the change manager, the rules do not cover it.
- `CHG-9008`: planned for 23 Dec 2026, inside the freeze `FRZ-1`. CR-9 is not met.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The change board reads the review and approves or rejects the request. An engineer makes the change. Where the rules do not cover a request, the change manager decides. Where a document and the request disagree, the requester settles it. The agent decides nothing and changes nothing.
