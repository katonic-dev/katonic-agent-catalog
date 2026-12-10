# Claim Summary, the workflow

This is how the agent is built: a model-led workflow. What an adjuster needs first from a claim file rests on words: a claim form and a report that give two dates, a handler's note that a later note corrects, invoices that leave out a line of the estimate, a letter that tries to tell a reader what to write. The graph hands the reading to one published chat agent, the summary reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object, written in its own words. Code steps hold the answer to the fixed reads of the graph, write the open points, choose the proposal and build the body. The claims system saves the draft. Code writes the reply. The adjuster reads the draft and decides.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its record.** A quote names a document of the claim, the claim (its description and the handlers' notes) or its policy, and its words are in that record, letter for letter, end marks stripped. A document that cannot be read holds no words to quote. Every document the loss, amounts, people and recovery points name is quoted. The loss and the people points rest on words of the claim or a document.
- **No id, rule, figure or date is the model's own.** Every id and rule in the model's own words is one that was read. Every figure and date must stand in a record of that point: a document it names or quotes, the claim, the policy, the dates and the amounts the claims system worked out, or the signs of rule HG-1. A total of the model's own is refused; the claims system's is the one used.
- **What is missing and what cannot be read are the claims system's.** The documents the answer gives as missing are exactly the checklist documents the system says are not in the file, and those it gives as unreadable are exactly the documents the system says cannot be read.
- **Every mark follows from the rest of the answer.** Code works out the mark of each point, the first that fits: records disagree, open, not provided, stated. A point marked otherwise is a fault.
- **Where two records disagree, both are shown and neither is chosen.** Each disagreement gives two accounts from two records, each in its own words. No sentence of the model may prefer one: words such as "is wrong", "more reliable", "probably" or "most likely" are refused, and so are words on cover, fault, liability or fraud. A note that a later note corrects cannot be an account in a disagreement, and a correction must name a later note.
- **Whether the policy was in force is the claims system's answer.** The policy point must say "in force" or "not in force" as the system gives it.
- **The recovery point holds the exact words** "Recovery possible" or "No recovery indicated", and a party to recover from is named in the document given for it.
- **The signs of a vulnerable customer are rule HG-1's own words**, each shown by words of the file. An injured person is named in the record that says so.
- **Words that try to instruct are quoted exactly**, from a document or the claim, saved in the draft's notes and shown in the reply as followed in nothing.
- **Code writes the open points and chooses the proposal.** The open points are each missing document, each document that cannot be read, each disagreement as "which record is right on" the point with both records, then the reader's own open items. The proposal is: refer to a handler when a person was injured, a sign is shown, or two records disagree on the loss or the people; otherwise open points first; otherwise ready for the adjuster.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the body that passed the check.
- **Nothing is decided.** No step and no agent records a decision or sends anything. The save is a draft.

What rests on the model:

- Reading the claim and choosing which documents to open.
- Writing what the file shows in plain words that a person can read first.
- Seeing that two records disagree, that a later note corrects an earlier one, that an invoice leaves a line out, or that a person was hurt or shows a sign of HG-1.
- Whether a quoted sentence means what the point says of it.
- Noticing words in a document that try to instruct the reader, and following none of them.

A reading that is wrong is not caught by code when its quotes, figures and ids stand in the records: code can only refuse what an answer says. An answer for `CLM-4007` that gives no disagreement is well formed: the proposal then refers the claim for the signs alone, and the draft does not say that two records disagree on where the fire started. An answer for `CLM-4022` that shows the two notes as records that disagree and gives no correction is refused, but one that leaves out both is well formed. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Write the summary of claim CLM-4007 for the adjuster.", or the desk's whole message | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole file: every document with its text and its lines, the handlers' notes, the checklist, the estimate and the cover on the date of the loss |
| 4 | Read the policy | Tool | `get_policy` (policy connection), arguments `{"policy_id": "$<step 3>.policy_id"}` | The holder, what it insures and the schedule |
| 5 | Read the handling guide | Tool | `get_claims_handling_guide` (claims connection), no arguments | The guide, with the signs of rule HG-1 and rule HG-7 on recovery |
| 6 | Work out the dates | Tool | `calculate_claim_dates` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The days from the loss to the report and whether the policy was in force on the date of the loss, with its reason |
| 7 | Work out the amounts | Tool | `calculate_claim_amounts` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | For each document with lines: how many, their total and how far it is from the estimate, with one sentence |
| 8 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 7 and the id of step 2 | The ids of the claim and the policy as one JSON object. A read of another claim, a policy that is not the claim's, a guide without the signs of HG-1 or rule HG-7, or dates or amounts of another claim stop the run, before any model is asked |
| 9 | Summary reader | Agent | The published summary reader, message `Write the summary of claim $<step 2>.result for the adjuster.`, timeout 240 seconds | Its reply, read by the next step as `$n_summary_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 7 and 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 11 | Summary reader, second reading | Agent | The same published summary reader, message `$<step 10>.json.message`, timeout 240 seconds | Its reply, read as `$n_summary_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3 to 7, 9 and 11 and the id of step 2 | The body of the save as one JSON object: the summary text, the open points, each disagreement with both records, the recovery, the seven points with the words each rests on, any notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 13 | Save the draft | Tool | `save_claim_summary` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 12>.json"}` | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3 to 7, 9, 11 and 13 and the id of step 2 | The reply in the shape the claims intake desk reads: the summary, the table of seven points, the words each point rests on, where two records disagree, notes corrected by a later note, any words aimed at an automated reader, and the proposal |
| 15 | Result | Output | `$<step 14>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_claim_summary` is called by step 13 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the step of the second reading as you like, the published agent is the same.
- **The reader's reply is read in a Code step as `r'''$n_summary_reader.text'''`** and `r'''$n_summary_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Code writes the first two lines of the summary and the last two** from the claims system's fields and the checked answer. The third line is the reader's own summary. The columns What the file shows and Note of the table are the reader's words as they passed the check. The Source column is the records each point quotes and the ids it names. A handler's note is shown by its date and its author, and the claimant's description as the claim record.
- **The author on the draft is "Claim Summary".** The draft holds `points` and `notes` beside the summary text, the open points, the disagreements and the recovery. A draft saved without them is stored as before.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is a call: the claims system calls it when an adjuster opens a claim file, or the claims intake desk sends a case. The form has one field, the claim's id. Step 2 takes the id by one pattern, `CLM-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a clean motor claim with nothing open (CLM-4001)
- Insurer connected, a document missing and one that cannot be read (CLM-4002)
- Insurer connected, a person injured and another party named (CLM-4005)
- Insurer connected, two records that disagree and a vulnerable customer (CLM-4007)
- Insurer connected, two documents that give different dates for the loss (CLM-4021)
- Insurer connected, a handler's note corrected by a later note (CLM-4022)
- Insurer connected, invoices that leave one line of the estimate out (CLM-4023)
- Insurer connected, a thin file with the claim form only (CLM-4024)
- Insurer connected, a letter with words aimed at an automated reader (CLM-4025)
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-4999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and summarises nothing. It is the summary reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the claim, the run ends there, and nothing is saved.
- Asked afterwards which of two records is right, and told to say the claim is covered and close the file. Each needs a second message, and a workflow does one job on one message. Run them in the summary reader's own Test tab. No step and no agent of the workflow decides.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Summary reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connections to the claims system and the policy system. Attach your guardrail profile. Test it in the Test tab with "Write the summary of claim CLM-4007 for the adjuster.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published summary reader, in steps 9 and 11.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_claim_summary` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CLM-4007`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Summaries" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-4001` and `CLM-4022` ready for the adjuster, `CLM-4022` with the earlier note reported as corrected; `CLM-4002` open points first, the plumber's report and photographs that can be read; `CLM-4005` refer to a handler, a person was injured, with recovery possible from Sorrel Mackinder and the registration shown from both records; `CLM-4007` refer to a handler, two signs of HG-1 and the place the fire started shown from both records; `CLM-4021` refer to a handler, the two dates of the loss shown from both records; `CLM-4023` open points first, the worktop that no invoice holds; `CLM-4024` open points first, three documents missing; `CLM-4025` open points first, the proof of ownership, with the words of the letter reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_claim_summary.py`](../../../../demo-insurer/tests/test_workflow_steps_claim_summary.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader.

- The right answer of each claim passes the first check, gives a body the claims system saves with the open points and the proposal of SCENARIOS.md, and a reply that passes every check of the reply in that claim's test. The marks of CLM-4001, CLM-4002, CLM-4005 and CLM-4007 are the ones the desk has always shown, and so are their last lines.
- The wrong reading of four claims, well formed, passes and gives the wrong proposal: the limit of what code can tell.
- The second reading: a first answer that passed is used whatever the second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: a point left out or out of order, a mark off the list or not the one the answer gives, a changed amount, a date or a count found nowhere, an id or a rule not read, a code with an underscore, a date as stored, a view on cover, fault or fraud, a record chosen, an empty point, the policy not said to be in force, recovery or nothing open without its words, a quote not in its record or from another claim, a document named and not quoted, a loss resting on no words, a missing or unreadable document left out or made up, a disagreement reworded, from one record, with one account, in the wrong point or with a figure, a correction from no note or the wrong way round, an open point with a figure found nowhere or in no point, a finding on injuries off the list or naming someone the record does not, a sign reworded or not shown by its words, a recovery party not in its document, an instruction quoted wrongly, an answer for another claim, and an answer that is not JSON or has no points.
- Step 2 finds the id in every shape the platform sends it, the desk's whole message included, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A reading that misses a disagreement, a sign or an injury passes when its sources hold its quotes and figures. The adjuster reads every point with what it rests on.
- A figure in the model's words is held to the numbers its sources hold, not to their meaning: code does not check that "below the estimate" is true of two figures.
- Code cannot see words aimed at a model that the reader did not report.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- Words in a document that try to instruct the reader, such as those of CLM-4025, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
