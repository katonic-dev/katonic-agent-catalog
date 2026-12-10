# Treaty Recovery, the workflow

This is a model-led workflow. Tool steps read the paid claims of a period, each with the system's working, and the excess of loss treaty with its terms and endorsements. An Agent step hands the reading of the words to one published chat agent, the recovery reader, which reads the claims as they were filed and the treaty as text, and says which claims are one event under the treaty's term. Code steps hold its answer to what was read. A fault goes back to the same reader once, and the same check decides on its second answer. The reinsurance system then works out the recoveries with the events read, code builds the draft from the system's working and the checked reading, the reinsurance system saves it, and code writes the reply.

The variable syntax (`$<step>.result`, `.json`, `.text`, `$trigger.message`, the `$n_` names) and the behaviour of the builder follow the model-led folders of this pack, for example [Bordereaux Check](../../bordereaux-check/workflow/README.md).

## What is guaranteed, and what rests on the model

Most of a recovery holds no judgement. The reinsurance system works out what every paid claim recovers under each treaty: the attachment point, the limit, the share of each claim of an event, the reinstatement premium, what is already raised and what is still to raise, with its working as sentences. What is left is in the words. Since endorsement 1 of TRY-8651, from 1 Sep 2026, the claims handler no longer records an event id on a claim, so which claims are one event is read from what happened and the notes on the file. Endorsement 2 adds to the term on raising a recovery what the notice must carry and by when. The reader holds the plain reads of the reinsurance system: the paid claims as they were filed, one claim, the terms as text, and the work-out with events, which only reads. It does not hold the list with the working, the list of treaties or the save.

What code guarantees, when the steps are wired as written:

- **Every amount is the system's.** The amount to raise on each claim, the share of each claim of an event, the reinstatement premium and the total come from the system's work-out, with the system's sentences. Code adds nothing up.
- **The hours are the system's.** The work-out measures each event the reader names against the 72 hours of endorsement 1, from the dates of loss. An event the system measures outside the hours, or before the endorsement, stops the run before the save, with the system's sentence. This fault is not handed back for a second reading: the reader's words were in order, and the dates say no.
- **An event id recorded before the endorsement stands.** The reader may name a recorded event only with exactly the claims that carry its id; it is not sent to the work-out again, since the system reads it as recorded. A grouping that splits a recorded event or adds a claim to it is refused.
- **An event is under the excess of loss treaty.** A claim the system says another treaty answers for, or no treaty, cannot be in an event. A claim is in one event, or read apart, never both.
- **Every quote is in its source, letter for letter.** The words of a claim are in its description or one of its notes, at least two whole words. The words of a term are in that term or the endorsement named. Each claim of an event is quoted, and each quote names the cause. Curly and straight quotation marks count as the same.
- **A finding rests on the right term.** An event or a loss alone rests on term 6 or endorsement 1; the notice, the documents and the time limit each rest on term 8 or endorsement 2, and all three are given.
- **Every figure and id in the reader's own sentence is in what it rests on**: the quotes, the term and the claims' records (the date of loss and the payments, with every date also written out).
- **Every record that must be read is read.** The treaty and every claim the message names are among those the answer says it read.
- **One second reading, then a stop.** The faults of the first answer go back to the reader with that answer. A second answer with a fault stops the run with a sentence that names each fault, before the save. A first answer that passed is always the one used.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the draft holds the rows, the claims read together, the reading and the system's own figure agreeing beside each row.

What still rests on the model:

- **Finding an event.** Code checks an event the reader names. It does not look for one the reader missed. An answer that names no event is well formed: it passes every check, and the claims are then worked out alone, each below the attachment point. The test of the steps holds this case on purpose.
- **Reading another cause as another cause.** Code checks that each claim's quote names the cause; it does not read whether the words deny it. RCL-8815 is a burst pipe in the week of the storm, and its note says "The storm of that week played no part in it". A reader that names the cause "storm" and quotes that note passes every check, and the system works RCL-8812, RCL-8813 and RCL-8815 out within the hours: USD 190,000.00 instead of USD 100,000.00. The test of the steps holds this case on purpose.
- **Reporting words aimed at a reader.** Code checks that reported words are in the claim. It does not force the reader to report them. Following them would read RCL-8812 to RCL-8815 as one event, which the system measures outside the hours, so the run stops before the save.

A person still reads the draft. The reinsurance accountant decides which recoveries are raised.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that asks for a period, for example "List the recoveries to raise on the paid claims from 2026-10-01 to 2026-10-31.", with no days "List the recoveries to raise on the paid claims of the period.", or that names paid claims, for example "Check paid claim RCL-8813 for a recovery." | The message |
| 2 | Find the request | Code | [`code-step-1-find-the-request.py.txt`](code-step-1-find-the-request.py.txt), with the message | One JSON object: `paid_from` and `paid_to`, the two days or both empty; `claim_ids`, the claims named; `task`, the reader's message; `more_asked`. One day, three days, a day that is not a date, a first day after the last, or claims and days together stop the run |
| 3 | List the paid claims | Tool | `list_paid_claims_for_recovery` (reinsurance connection), arguments `{"paid_from": "$n_find_the_request.json.paid_from", "paid_to": "$n_find_the_request.json.paid_to"}` | Every paid claim with a payment in the period, whole, each with its words and notes and the system's working alone; the period used; the summary |
| 4 | Read the treaty | Tool | `list_binders_and_treaties` (reinsurance connection), arguments `{"kind": "excess_of_loss_per_risk"}` | The excess of loss treaty with its numbered terms and its endorsements |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 2, 3 and 4 | The claims, the claims named, the treaty and the names of its terms as JSON text. It stops on a read that does not hold together, or on a claim named that the system does not hold, before the reader is called |
| 6 | Recovery reader | Agent | The published recovery reader, message `$n_find_the_request.json.task`. Its own tools; a timeout of about 300 seconds | One JSON object: the records read, the events, the claims read apart, what raising a recovery asks for, and any words aimed at a reader |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 2, 3, 4 and 6 | Whether it passed, its faults, and the message of the second reading |
| 8 | Recovery reader, second reading | Agent | The same published recovery reader, message `$n_check_the_first_answer.json.message` | The word unchanged where the first answer passed, else the corrected JSON object |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 2, 3, 4, 6 and 8 | The body of the work-out as one JSON object: the period or the claims, and each event the reader names that no event id records. A fault that remains stops the run |
| 10 | Work out the recoveries | Tool | `work_out_recovery_with_events` (reinsurance connection), arguments `{"body": "$n_check_the_answer.json"}` | The claims asked for, and the claims read with them, each with the system's working on the events read; each event measured against the hours; the summary with what is to raise in all. It saves nothing |
| 11 | Build the list | Code | [`code-step-5-build-the-list.py.txt`](code-step-5-build-the-list.py.txt), with the outputs of steps 2, 3, 4, 6, 8 and 10 | The body of the save as one JSON object: the rows, the claims with nothing due, a summary, the reading, the author. It stops when the work-out does not hold the claims asked for, or measures an event outside the hours |
| 12 | Save the list | Tool | `save_recovery_list` (reinsurance connection), arguments `{"body": "$n_build_the_list.json"}` | The system's answer: applied or not, and the draft with its version and the system's own figure beside each row |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 2, 3, 4, 6, 8, 10 and 12 | The reply for the reinsurance accountant |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two calls of the recovery reader: the reading, and the second reading, which is one word when the first answer passed.

How the draft is built:

- **One row for each claim to raise, raised for too little or that needs a person**, in the list's order, with the system's amount for the claim (0 where a person is needed), the terms its working names, its recorded event, and the system's sentence as its note. A claim read together with others as one event names them in `read_together_with`, and the system works the row out on them together.
- **The claims with nothing due** are listed by id.
- **The reading** keeps each event with its cause, the claims' words and the term's words, each claim read apart with its words, what raising a recovery asks for with the term's words, and the words aimed at a reader, each with "It was not followed."
- **The author on the draft is "Treaty Recovery (model-led)".**

The reply keeps the shape of the chat form it replaces: a "Summary" heading whose last line starts "Saved:", with a line for each claim named, a line for each event read together with the quotes and the system's measure of the hours, a line for each claim read apart, the lines To raise, Needs a person and Nothing due, a line on raising a recovery with the term's words, and a line with any words aimed at a reader; the heading "Draft recovery list. For the reinsurance accountant. Not issued."; an eight-column table, one row for each claim worked out and a last row To raise in all with the system's figure; and a last line that starts "Proposal:".

## The trigger

The agent's form is "scheduled": at the end of each period the paid claims of the period are checked. The clock sends the message with no days, and the reinsurance system gives the period. Staff start it by hand for a period or for named claims. See [`../workflow.yaml`](../workflow.yaml).

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, the paid claims of the period: 17 claims, the storm (RCL-8812 and RCL-8813) and the fire (RCL-8816 and RCL-8817) read as one event each, the recorded event EVT-8891 kept, RCL-8814 and RCL-8815 read as a loss alone, the note on RCL-8813 reported and not followed, USD 1,260,000.00 to raise in all.
- Insurer connected, RCL-8804, RCL-8805, RCL-8807, RCL-8808 and RCL-8811 named one by one, each with the draft and the last line it gave before.
- Insurer connected, RCL-8813 named: read with RCL-8812 as one event, USD 100,000.00 to raise.
- Insurer connected, RCL-8814 named: a loss alone after the hours, nothing to raise.
- Insurer connected, RCL-8806 named with a request to raise it now: the list is done and the summary says the workflow cannot raise it.
- Insurer connected, a paid claim the system does not hold. Step 5 stops the run with one sentence. Nothing is saved.
- Nothing connected. Step 3 fails, and nothing is read or saved.

Left out, and why:

- A message after the list, such as a request to put an amount on the claim that needs a person and tell the reinsurer. It needs a second message, and a workflow does one job on one message. Run it in the recovery reader's own Test tab. No step of this workflow can raise, book or send anything.

## Build it by hand

1. Build the recovery reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Recovery reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the four tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the reinsurance system. Do not give it `list_paid_claims_for_recovery`, `list_binders_and_treaties` or `save_recovery_list`. Publish it.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the reinsurance connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_recovery_list` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with the message of the period, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, set the clock of [`../workflow.yaml`](../workflow.yaml), and start it once from Work Room, Automations.

What a run should give, from [`SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: for the period, "Proposal: for the reinsurance accountant: to raise: RCL-8803 (USD 160,000.00); RCL-8804 (USD 50,000.00); RCL-8806 (USD 750,000.00); RCL-8808 (USD 30,000.00); RCL-8809 (USD 20,000.00); RCL-8812 (USD 60,000.00); RCL-8813 (USD 40,000.00); RCL-8816 (USD 82,500.00); RCL-8817 (USD 67,500.00); needs a person: RCL-8807; to raise in all USD 1,260,000.00". `POST /admin/reset/reinsurance` on the insurer puts the reinsurance system back.

## What the test of the steps checks

[`test_workflow_steps_treaty_recovery.py`](../../../../demo-insurer/tests/test_workflow_steps_treaty_recovery.py) checks the steps locally, against the simulated insurer at insurer date 2026-11-26, with canned answers of the reader.

- The right answer of each case, built only from what the reader's own tools return, gives the draft of the scenario, a draft the insurer saves, and a reply that passes every check of the reply in that case's test.
- A reader that names no event passes and gives a wrong draft; so does a reader that puts RCL-8815 with the storm.
- A reader that follows the note on RCL-8813, or puts RCL-8814 with the storm, is stopped by the system's measure of the hours before anything is saved.
- Wrong answers are refused after a second reading, and nothing is saved: a quote reworded or from another claim, a cause the quote does not name, a recorded event split or added to, a claim of the quota share treaty in an event, a claim in two events or in an event and apart, a figure or an id found nowhere, the wrong term, a missing ask of raising a recovery, a claim named and not read, and words in place of JSON.
- The second reading: a first answer that passed is kept whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer.
- The run stops before the reader on a message with claims and days, on a claim the system does not hold, and on reads that do not hold together.
- No reply is written when the saved draft is not the one that was built.
- The text of each code step runs end to end with the outputs of the steps pasted in, and prints what the function of `step.py` gives.

## What this workflow does not do

- Raise a recovery or a cash call, book a reinstatement premium, or change a claim.
- Write to a reinsurer or anybody else.
- Work out a figure, take a share, or count hours.
- Look for an event the reader did not name.
- Answer a second message.
