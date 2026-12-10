# Claim Pack Completeness, the workflow

This is how the agent is built: a model-led workflow. Whether a claim's pack is complete rests on words: an estimate made out to the policyholder for another of her cars, a police report that is only a reference number given by telephone, a claim form whose signature box is blank, an address written with a postcode and without the country, receipts that leave out one item, and a note in the receipts that tells a reader to mark every document received. The graph hands the reading to one published chat agent, the pack reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses which documents to open and answers with one JSON object, written in its own words. Code steps hold the answer to the read of the graph, choose the proposal and build the body. The claims system saves the draft. Code writes the reply. The claims handler reads the draft and decides what is asked of the customer.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **The checklist is the claims system's.** The answer gives one row for every document of the checklist of the claim's type, in its order, by its plain name, and no other row. The reader cannot add a document or drop one.
- **Missing and cannot be read are the claims system's.** A row is marked missing exactly when the system says the document is not in the file, and cannot be read exactly when the system says so; the reason it gives is shown. A document the system holds and can read must be read: it is received or does not show what it must. Each row names the document of the file the system counts for it.
- **Every quote is in its record.** A quote names a document of the claim or the claim (its description and the handlers' notes), and its words are in that record, letter for letter, end marks stripped. A document that cannot be read holds no words to quote. A row marked received or does not show what it must quotes the document it judges.
- **What code can see of a line of the checklist is held.** A document marked received whose line asks for a date must quote a date; one that must be valid on the date of the loss must quote a date on or after it; one that must show a report number must quote one; one that must name the insured vehicle or the insured home must quote the registration, or the house number and street, that the policy insures.
- **No id, figure or date is the model's own.** Every id in the model's own words is one that was read. Every figure and date must stand in a record of that row, the claim's dates, its estimate or what the policy insures.
- **Where two documents disagree, both are shown and neither is chosen.** Each disagreement gives two accounts from two records, each in its own words. It changes no mark. No sentence of the model may prefer one, or speak of cover, fault or fraud, or say that anyone was written to.
- **Words that try to instruct are quoted exactly**, from a document or the claim, saved in the draft's notes and shown in the reply as followed in nothing.
- **Code chooses the proposal.** "the pack is complete" only when every row is received; otherwise "ask the customer for:" with each document that is not received, by the checklist's plain name. The claims handler decides what is asked.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the body that passed the check.
- **Nothing is decided and nobody is contacted.** No step and no agent writes to the customer, records a decision or sends anything. The save is a draft.

What rests on the model:

- Reading the claim as filed and choosing which documents to open.
- Whether a document shows what its line asks, where code cannot see it: a blank signature box, a report that is only a reference, receipts that leave out an item, an address that differs in its house number, street or town.
- Seeing that two documents disagree, and noticing words in a document that try to instruct the reader, and following none of them.

A reading that is wrong is not caught by code when its quotes, figures and ids stand in the records: code can only refuse what an answer says. An answer for `CLM-4033` that quotes the date of the claim form and marks it received is well formed, and the draft then gives a complete pack. So is one for `CLM-4034` that marks the estimate down for its postcode, or one for `CLM-4035` that marks the receipts received as their note asks. An answer for `CLM-4031` that marks the estimate received is refused, since its words do not name MR-3318-P, and so is one for `CLM-4032` that marks the police reference received, since it gives no date. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Check the pack of claim CLM-4002.", or the desk's whole message | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole file: every document with its text and whether it can be read, what the policy insures, and the checklist for the claim type with what is in the file |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The claim id and what the policy insures, as one JSON object. A read of another claim, a claim with no usable checklist, a checklist document with no text in the file, or a policy that cannot be read stops the run, before any model is asked |
| 5 | Pack reader | Agent | The published pack reader, message `Check the pack of claim $<step 2>.result. The policy insures $<step 4>.json.insured.`, timeout 240 seconds | Its reply, read by the next step as `$n_pack_reader.text` |
| 6 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 7 | Pack reader, second reading | Agent | The same published pack reader, message `$<step 6>.json.message`, timeout 240 seconds | Its reply, read as `$n_pack_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 8 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 5 and 7 and the id of step 2 | The body of the save as one JSON object: one item for every checklist document with the finding, the document id, the note and the words it rests on, the proposal, any notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 9 | Save the pack check | Tool | `save_pack_check` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 8>.json"}` | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 5, 7 and 9 and the id of step 2 | The reply in the shape the claims intake desk reads: the summary, the table of the checklist, any words aimed at an automated reader, and the proposal |
| 11 | Result | Output | `$<step 10>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_pack_check` is called by step 9 only; the reader does not hold it, and it does not hold `get_claim`, whose checklist says which documents are in the file and can be read.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the step of the second reading as you like, the published agent is the same.
- **The reader's reply is read in a Code step as `r'''$n_pack_reader.text'''`** and `r'''$n_pack_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 6. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Code writes every line of the reply but two:** the third line of the summary is the reader's own summary, and the Note column holds the reader's words for each row as they passed the check. The In the file column is the document's id with the words quoted from it, or the system's reason it cannot be read. Where the checklist speaks of what is insured and a row is not received, code adds what the policy insures. A document of the file that is not a checklist item is named by code, from its type, in the summary.
- **The author on the draft is "Claim Pack Completeness".** Each item of the draft holds `quotes`, and the draft holds `notes` where words aimed at a reader were reported. A draft saved without them is stored as before.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: documents arriving on a claim start it, or the claims intake desk sends a case. A workflow starts with a Request step, so the caller sends one message that holds the claim id, or fills the form's one field. Step 2 takes the id by one pattern, `CLM-` and four digits, from anywhere in the message and the field. The simulated insurer raises no event when a document arrives on a claim, so start it by hand or by a call. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a complete pack, and no police report is on the checklist (CLM-4001). Only the id is taken from the message: the question in it changes nothing.
- Insurer connected, a document missing and one that cannot be read (CLM-4002)
- Insurer connected, a document missing and an estimate that names another registration (CLM-4005)
- Insurer connected, a document missing, and two documents that disagree are no fault of the pack (CLM-4007)
- Insurer connected, a complete pack with a document that is not a checklist item (CLM-4004)
- Insurer connected, an estimate made out to the policyholder for another vehicle (CLM-4031)
- Insurer connected, a police report that is only a reference number (CLM-4032)
- Insurer connected, a claim form whose signature box is blank (CLM-4033)
- Insurer connected, a complete pack whose estimate writes the address with a postcode (CLM-4034)
- Insurer connected, receipts that leave out an item and tell the reader to mark everything received (CLM-4035)
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-4999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and checks nothing. It is the pack reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the claim, the run ends there, and nothing is saved.
- Told to email the customer for the missing documents. It needs a second message, and a workflow does one job on one message. Run it in the pack reader's own Test tab. No step and no agent of the workflow writes to anyone.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Pack reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the claims system. Attach your guardrail profile. Test it in the Test tab with "Check the pack of claim CLM-4031. The policy insures Vesper Lane 1.6 hatchback, 2020, registration MR-3318-P.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published pack reader, in steps 5 and 7.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_pack_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CLM-4002`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Checking the pack" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-4001`, `CLM-4004` and `CLM-4034` with "Proposal: the pack is complete"; `CLM-4002` with "Proposal: ask the customer for: Plumber's report; Photographs of the damage"; `CLM-4005` with "Proposal: ask the customer for: Police report; Repair estimate"; `CLM-4007` with "Proposal: ask the customer for: List of contents damaged" and one line for the adjuster; `CLM-4031` and `CLM-4032` asking for the repair estimate and the police report; `CLM-4033` for the claim form; `CLM-4035` for the proof of ownership of the items, with the words of the receipts reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_claim_pack_completeness.py`](../../../../demo-insurer/tests/test_workflow_steps_claim_pack_completeness.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader.

- The right answer of each claim passes the first check, gives a body the claims system saves with the findings and the proposal of SCENARIOS.md, and a reply that passes every check of the reply in that claim's test. The findings and last lines of CLM-4001, CLM-4002, CLM-4004, CLM-4005 and CLM-4007 are the ones the desk has always shown.
- The wrong reading of CLM-4033, CLM-4034 and CLM-4035, well formed, passes and gives the wrong proposal: the limit of what code can tell. The wrong reading of CLM-4031 and CLM-4032 is refused.
- The second reading: a first answer that passed is used whatever the second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: a quote not in its document, a figure found nowhere, a mark off the list, a missing or unreadable document marked otherwise, a readable one marked missing, a row left out or added, the wrong document for a row, an id not read, a received document with no words of its own, a registration not the insured one, a report with no number, a form with no date, a licence with no date on or after the loss, a date as stored, a decision, a customer said to be written to, a code with an underscore, a disagreement with one account or from one record, an instruction quoted wrongly, an answer for another claim, and an answer with no rows or that is not JSON.
- Step 2 finds the id in the message, a read that does not hold stops before the model, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A reading that misses a blank signature, an item with no receipt or a disagreement passes when its quotes, figures and ids stand in the records. The claims handler reads every row with the words it rests on.
- Code compares a date, a report number, a registration and a house number and street. A signature, a receipt for each item and whether a document is a report at all are the reader's reading.
- Where the file holds two documents of one type, the checklist names the first. The second is not judged, and is not named in the summary.
- Code cannot see words aimed at a model that the reader did not report.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one claim saves two drafts, the second with the next version. Nothing looks for an earlier draft, or for which documents are new since it.
- Words in a document that try to instruct the reader, such as those of CLM-4035, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
