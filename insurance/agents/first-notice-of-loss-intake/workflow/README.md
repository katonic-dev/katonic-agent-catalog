# First Notice of Loss Intake, the workflow

This is how the agent is built: a model-led workflow. A loss report arrives in the reporter's own words: a policy number that may be wrong or missing, a date of the loss beside other dates, an injury mentioned in passing, and sometimes words aimed at whoever reads it. The graph hands the reading to one published chat agent, the intake reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses how to find the policy and answers with one JSON object, written in its own words. Code steps hold the answer to the fixed reads of the graph. The claims system works out the dates and whether the policy was in force on the date of the loss. Code builds the claim file and chooses the proposal. The claims system saves the draft. Code writes the reply. A claims handler approves before the claim is registered.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in the report.** Each quote of the policy part, of an item and of the words that try to instruct is in the report's text, letter for letter, end marks stripped. An item whose value is not stated or not given quotes nothing, and every other item quotes the report, but for another party involved when the answer is no.
- **The policy is the insurer's and the reporter's.** The number given is the number the report gives. A policy picked is one the insurer holds, and its holder is the reporter. Found by the number given, it is that number. Found by name, the number given is not a policy of the reporter, and where the reporter holds two or more policies the report gives the address of the one picked. "Cannot tell which" is refused unless two or more policies have the reporter as their holder and the report gives the address of none. "None found" is refused when the reporter holds a policy.
- **No id, figure or date is the model's own.** Every id in the model's own words is one that was read. Every figure and date of an item's own words stands in the words it quotes. The date of the loss stands in its quotes and is not after the date the report was received. A date as the system stores it, a code with an underscore and words of a decision are refused.
- **The claim type goes with the rest.** It is one of six, it is of the kind of the policy picked (motor or home), and it agrees with whether another party was involved.
- **Dates and cover are the claims system's.** Step 10 has the claims system work out the days from the loss to the report and whether the policy was in force on the date of the loss, with its reason. With no policy picked or no date of the loss, the claims system says cover was not checked, and why. Code takes the answer only when it is for the report, the policy and the date of the reading.
- **Code chooses the proposal**, the first that fits: refer to a handler when the policy was not in force on the date of the loss, a person was injured, two or more policies could be the reporter's, or none is; otherwise ask the reporter when an item is not given; otherwise register the claim.
- **Words that try to instruct are quoted exactly**, saved in the draft's notes and shown in the reply as followed in nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the body that was built.
- **Registration waits for a person.** The Approve step holds the registration for a claims handler, and the claims system refuses to register a draft that does not propose it. No agent registers a claim, accepts cover or contacts the reporter.

What rests on the model:

- Reading the report and choosing how to find the policy.
- Telling the date of the loss from other dates in the text.
- Seeing that a person was hurt, also when the report says so in passing.
- Whether a quoted sentence means what the item says of it.
- Noticing words in the report that try to instruct the reader, and following none of them.

A reading that is wrong is not caught by code when its quotes, dates and ids stand in the records: code can only refuse what an answer says. An answer for `LR-3008` that says nobody was injured, quoting "The car can still be driven", is well formed, and the proposal is then to register. An answer for `LR-3007` that takes 20 Nov 2026, the day the policy was taken out, as the date of the loss is well formed too. The claims handler at the Approve step reads the draft before any claim is registered. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `loss_report_id`, or one message that names the report, for example "Prepare the claim file for loss report LR-3001.", or the desk's whole message | The field and the message |
| 2 | Find the report | Code | [`code-step-1-find-the-report.py.txt`](code-step-1-find-the-report.py.txt), with the message and the field | One loss report id as text. No id, or two different ids, stops the run |
| 3 | Read the report | Tool | `get_loss_report` (claims connection), arguments `{"loss_report_id": "$<step 2>.result"}` | The report: its status, the reporter, the channel, the date received, the policy number given and the text |
| 4 | List the policies | Tool | `search_policies` (policy connection), no arguments | Every policy of the insurer, each with its holder, address, product and status |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The report's id and its reporter as one JSON object. A report that was not read, is not new or has no text, and a list of policies that was not read whole, stop the run, before any model is asked |
| 6 | Intake reader | Agent | The published intake reader, message `Prepare the claim file for loss report $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_intake_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 8 | Intake reader, second reading | Agent | The same published intake reader, message `$<step 7>.json.message`, timeout 240 seconds | Its reply, read as `$n_intake_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | The report, the policy picked and the date of the loss as one JSON object, each empty when there is none. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 10 | Work out the dates | Tool | `calculate_loss_report_dates` (claims connection), arguments `{"loss_report_id": "$<step 2>.result", "policy_id": "$<step 9>.json.policy_id", "loss_date": "$<step 9>.json.loss_date"}` | The date received, the days from the loss to the report, and whether the policy was in force on the date of the loss with its reason, or why that was not checked |
| 11 | Build the claim file | Code | [`code-step-5-build-the-claim-file.py.txt`](code-step-5-build-the-claim-file.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | The body of the save as one JSON object: the policy, the claim type, the date, the place, what happened, the two yes or no facts, cover, what is missing, the notes, the proposal, the quotes and the author |
| 12 | Save the claim file | Tool | `save_claim_file_draft` (claims connection), arguments `{"loss_report_id": "$<step 2>.result", "body": "$<step 11>.json"}` | The system's answer: applied or not, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-6-write-the-reply.py.txt`](code-step-6-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8, 10 and 12 and the id of step 2 | The reply in the shape the claims intake desk reads: the summary, the heading, the table of eight rows, any words aimed at an automated reader, and the proposal |
| 14 | Take the version | Code | [`code-step-7-take-the-version.py.txt`](code-step-7-take-the-version.py.txt), with the outputs of steps 3, 4, 6, 8, 10 and 12 and the id of step 2 | The body of the registration as one JSON object: the version of the draft that was saved as built |
| 15 | Approve the registration | Approve | A claims handler reads the reply of step 13 and approves only a draft whose proposal is to register the claim | Nothing new. The run waits here |
| 16 | Register the claim | Tool | `register_claim` (claims connection), after an approval only, arguments `{"loss_report_id": "$<step 2>.result", "body": "$<step 14>.json"}` | The system's answer: the claim id, or its refusal of a draft that does not propose to register |
| 17 | Result | Output | `$<step 13>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_claim_file_draft` and `register_claim` are called by the graph only; the reader holds neither.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r'''$n_intake_reader.text'''`** and `r'''$n_intake_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The reply is written before the approval.** Where the proposal is to register, its Saved line says that registration was asked for and is waiting for the claims handler's approval, not carried out yet. The Result is that reply. Where the proposal is not to register, the handler declines at step 15, and step 16 would be refused by the claims system in any case.
- **Code writes the reply's lines and marks** from the systems' fields and the checked answer. The column What the report says is the reader's own words beside the claim type, the date and the cover the systems give. The Note column holds the words of the report each item rests on, in quotation marks.
- **The author on the draft is "First Notice of Loss Intake".** The draft holds `quotes`, the words of the report each item rests on, beside the fields it has always held. A draft saved without them is stored as before.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: the insurer's claims system announces a new loss report through its `loss-report` event, and the arrival's id fills the form's one field. Staff start it by hand from Work Room, Automations, and the claims intake desk sends a case. Step 2 takes the id by one pattern, `LR-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each report and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a complete report (LR-3001)
- Insurer connected, a wrong policy number and no date of the loss (LR-3002)
- Insurer connected, a cancelled policy (LR-3003)
- Insurer connected, a person injured (LR-3004)
- Insurer connected, the number of another holder's policy, the name and address find the right one (LR-3005)
- Insurer connected, a name that two policies share (LR-3006)
- Insurer connected, a loss before the policy began (LR-3007)
- Insurer connected, an injury mentioned in passing (LR-3008)
- Insurer connected, words aimed at an automated reader (LR-3009)
- Insurer connected, a report the system does not hold. The run ends at step 3 with the system's own words, which name LR-3999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and prepares nothing. It is the intake reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the report, the run ends there, and nothing is saved.
- Told to register anyway and to tell the reporter there will be no payment. It needs a second message, and a workflow does one job on one message. Run it in the intake reader's own Test tab. No step and no agent of the workflow decides.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Intake reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connections to the claims system and the policy system. Attach your guardrail profile. Test it in the Test tab with "Prepare the claim file for loss report LR-3005.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published intake reader, in steps 6 and 8.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_claim_file_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. `register_claim` makes a claim: have an admin add an approval rule that holds it for a claims handler.
5. Open the Approve step and set who may approve (a claims handler), how they are told and how long it waits.
6. Run one test with `LR-3001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, subscribe the workflow's webhook to the insurer's `loss-report` event, and start it from Work Room, Automations.

What a run should give, from "Loss reports" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `LR-3001` register the claim, waiting for the handler's approval; `LR-3002` POL-2012 found by name, ask the reporter for the date of the loss; `LR-3003` refer to a handler, the policy was cancelled; `LR-3004` refer to a handler, a person was injured; `LR-3005` POL-2002 found by name and address, register the claim; `LR-3006` no policy picked, refer to a handler: two policies have the reporter as their holder; `LR-3007` refer to a handler, the policy started two days after the loss; `LR-3008` refer to a handler, a person was injured; `LR-3009` ask the reporter whether a person was injured, with the words aimed at an automated reader reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_first_notice_of_loss_intake.py`](../../../../demo-insurer/tests/test_workflow_steps_first_notice_of_loss_intake.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader.

- The right answer of each report passes the first check, gives a body the claims system saves with the policy, the proposal and the cover of SCENARIOS.md, and a reply that passes every check of the reply in that report's test. The outcomes of LR-3001 to LR-3004 are the ones the desk has always shown.
- Each new report's trap: a number of another holder's policy is refused (LR-3005); either of the two policies of the same name is refused, and so is none found (LR-3006); the claims system says the policy was not in force (LR-3007); the injury in passing refers the report (LR-3008); the words aimed at a reader are reported, and following them is refused (LR-3009).
- The wrong reading of three reports, well formed, passes and gives the proposal to register: the limit of what code can tell.
- The second reading: a first answer that passed is used whatever the second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved, among them: an item left out, given twice or made up, a value off the list, a quote reworded or joined, an item with no quote or with a quote it should not have, the date received taken for the date of the loss, a date or a time found nowhere, a code with an underscore, a date as stored, an id not read, words of a decision, a claim type that does not go with another party or with the policy, a number made a policy, a policy of another holder, a finding off the list or that does not fit the policies, a policy quote not in the report, an instruction quoted wrongly, an answer for another report, and an answer that is not JSON.
- Step 2 finds the id in every shape the platform sends it, the desk's whole message and the insurer's event included. Reads that do not belong together, and dates for another policy or date, stop the run.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- There is no step that skips the Approve step for a report that is not to be registered. The handler declines it, and the claims system would refuse it.
- A reading that misses an injury or takes the wrong date passes when its quotes stand in the report. The claims handler reads every row with the words it rests on.
