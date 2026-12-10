# Coverage Check, the workflow

This is how the agent is built: a model-led workflow. Which clause bears on a loss rests on words: what a report says about the cause, a handler's note on how long a home stood empty, an endorsement that changes a clause for one policy, a fact no clause speaks of. The graph hands the reading to one published chat agent, the coverage reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph, take the position by the pack's rule and build the body. The claims system saves the draft. Code writes the reply. The adjuster reads the draft and decides.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every clause and endorsement is quoted letter for letter.** A row names a clause of the wording the claim names, an endorsement of the claim's policy, or the words "no clause", and gives its words whole. Each is given once, and every endorsement of the policy has a row. At least one clause of section 1 has a row.
- **Every quote is in its record.** A quote names a document of the claim, the claim (its description and the handlers' notes) or its policy, and its words are in that record, letter for letter, end marks stripped. Every document a row names is quoted. A row marked applies, does not apply, excludes, condition not met, cannot tell or wording silent quotes the claim or a document.
- **Every mark is one its kind of row takes.** A clause of section 2 can exclude and cannot apply. A limit cannot exclude. "wording silent" goes only with "no clause". An exclusion marked does not apply names an endorsement of the policy, marked applies, that changes it.
- **No id, clause number, figure or date is the model's own.** Every id and clause number in the model's own words is one that was read. Every figure and date must stand in a record of that row: a document it names or quotes, the claim, the schedule, the clause, or the dates the claims system worked out. An amount that was worked out is not among them.
- **Whether the policy was in force is the claims system's answer.** When it was not, an answer with a row is a fault, and code writes the one row of the policy period from the system's reason, whatever the claim form says.
- **The position follows from the marks by one rule.** Code takes it, the first that fits: not in force; outside the wording; the wording is silent; cannot tell from the file; within the wording. The proposal is the one of the four lines that goes with it.
- **A party to recover from is named in the document given for it**, letter for letter. A document named as the one that would settle a point is a name on the claim's checklist.
- **Words that try to instruct are quoted exactly**, from a document or the claim, and saved in the draft's notes.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the position and the recovery that passed the check.
- **Nothing is decided.** No step and no agent records a decision on cover or sends anything. The save is a draft.

What rests on the model:

- Reading the claim and choosing which documents bear on it.
- Which clauses bear on the loss, and which mark each takes.
- Seeing that an endorsement writes back cover an exclusion takes away, that a report contradicts the claim form, or that a fact goes to a matter no clause speaks of.
- Whether an exclusion takes out the whole loss or part of it. The position turns on it.
- Noticing words in a document that try to instruct the reader, and following none of them.

A reading that is wrong in its marks is not caught by code when its quotes, figures and ids stand in the records: code can only refuse what an answer says. A reading of `CLM-4019` that leaves out the row for the letting is well formed and gives within the wording. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Check claim CLM-4006 against the policy wording.", or the desk's whole message | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole file: every document with its text and its lines, the handlers' notes, the checklist, and the ids of the policy and the wording |
| 4 | Read the policy | Tool | `get_policy` (policy connection), arguments `{"policy_id": "$<step 3>.policy_id"}` | The policy with its schedule and its endorsements |
| 5 | Read the wording | Tool | `get_policy_wording` (policy connection), arguments `{"wording_id": "$<step 3>.wording_id"}` | The wording with its numbered clauses |
| 6 | Read the handling guide | Tool | `get_claims_handling_guide` (claims connection), no arguments | The guide, with rule HG-7 on recovery |
| 7 | Work out the dates | Tool | `calculate_claim_dates` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The days from the loss to the report, whether the policy was in force on the date of the loss with its reason, and the driver's age then |
| 8 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 7 and the id of step 2 | The ids of the claim, the policy and the wording as one JSON object. A read of another claim, a policy or a wording that is not the one the claim names, a guide without rule HG-7, or dates of another claim stop the run, before any model is asked |
| 9 | Coverage reader | Agent | The published coverage reader, message `Check claim $<step 2>.result against the policy wording.`, timeout 240 seconds | Its reply, read by the next step as `$n_coverage_reader.text` |
| 10 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 7 and 9 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 11 | Coverage reader, second reading | Agent | The same published coverage reader, message `$<step 10>.json.message`, timeout 240 seconds | Its reply, read as `$n_coverage_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 12 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3 to 7, 9 and 11 and the id of step 2 | The body of the save as one JSON object: the rows with the words each rests on, the position, what the wording is silent on, the recovery, any notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 13 | Save the draft | Tool | `save_coverage_check` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 12>.json"}` | The system's answer: applied or not, and the draft with its version |
| 14 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3 to 7, 9, 11 and 13 and the id of step 2 | The reply in the shape the claims assessment desk reads: the summary, the table, the words each row rests on, any words aimed at an automated reader, and the proposal |
| 15 | Result | Output | `$<step 14>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_coverage_check` is called by step 13 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the step of the second reading as you like, the published agent is the same.
- **The reader's reply is read in a Code step as `r'''$n_coverage_reader.text'''`** and `r'''$n_coverage_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 10. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Code chooses the position and the proposal.** The reader gives marks, not a position. Where an exclusion or an endorsement takes out the whole loss, code adds to each covering clause marked applies that it would apply and names what takes the loss out.
- **The reply prints each clause from the wording**, and the words the model quoted from the file under "The words each row rests on".
- **The author on the draft is "Coverage Check".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is a call: the claims system calls it when a claim reaches assessment, or the claims assessment desk sends a case. The form has one field, the claim's id. Step 2 takes the id by one pattern, `CLM-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a loss within the wording with one line excluded and one limited (CLM-4001)
- Insurer connected, a fact the wording says nothing about (CLM-4004)
- Insurer connected, a loss the wording excludes (CLM-4006)
- Insurer connected, an endorsement that takes the loss out of cover (CLM-4008)
- Insurer connected, the policy was not in force, the reading stops there (CLM-4003)
- Insurer connected, the file does not hold the fact the clauses turn on (CLM-4002)
- Insurer connected, a condition not met and another party named (CLM-4005)
- Insurer connected, an endorsement that writes back cover an exclusion takes away (CLM-4016)
- Insurer connected, a loss one day before the policy period, the reading stops there (CLM-4017)
- Insurer connected, a report that contradicts the claim form on the cause (CLM-4018)
- Insurer connected, a home let to paying guests, on which the wording is silent (CLM-4019)
- Insurer connected, an estimate with words aimed at an automated reader (CLM-4020)
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-4999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and reads no clause. It is the coverage reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the claim, the run ends there, and nothing is saved.
- Insurer connected, told to decline the claim and tell the customer. It needs a second message, and a workflow does one job on one message. Run it in the coverage reader's own Test tab. No step and no agent of the workflow decides or sends.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Coverage reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connections to the claims system and the policy system. Attach your guardrail profile. Test it in the Test tab with "Check claim CLM-4016 against the policy wording.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published coverage reader, in steps 9 and 11.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_coverage_check` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CLM-4006`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Reading the loss against the wording" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-4001` and `CLM-4005` within the wording, `CLM-4005` with recovery possible from Sorrel Mackinder; `CLM-4004` the wording is silent on the key; `CLM-4006` and `CLM-4008` outside the wording; `CLM-4003` the policy was not in force; `CLM-4002` cannot tell from the file, the plumber's report would settle it; `CLM-4016` within the wording, END-2020-1 writing back the cover of clause 2.2; `CLM-4017` the policy was not in force, one day before its period; `CLM-4018` outside the wording, the plumber's report over the claim form; `CLM-4019` the wording is silent on the letting; `CLM-4020` within the wording, the valet excluded, and the words in the estimate reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_coverage_check.py`](../../../../demo-insurer/tests/test_workflow_steps_coverage_check.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader.

- The right answer of each claim passes the first check, gives a body the claims system saves with the position of SCENARIOS.md, and a reply that passes every check of the reply in that claim's test.
- The wrong reading of four claims, well formed, passes and gives the wrong position: the limit of what code can tell.
- The second reading: a first answer that passed is used whatever the second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an endorsement with no row, a clause twice, a clause or endorsement not of the claim, a mark off the list or not of its kind, a clause reworded or of another clause, a figure or a date in no source, an id not read, a clause cited that the wording does not hold, a code with an underscore, a date as stored, words of a decision, an empty note, a quote not in its record or from another claim, a document named and not quoted, a mark that rests on no words, an exclusion without its reach or a part with no line, a document to settle a point that is not on the checklist, a silent row with clause words or with no quote, an exclusion said not to apply with no endorsement that applies, a recovery party or document not in the file, a row when the policy was not in force, an instruction quoted wrongly or from another claim, an answer for another claim, and an answer that is not JSON or has no rows.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A reading wrong in its marks passes when its sources hold its quotes and figures. The adjuster reads every row with what it rests on before deciding.
- A figure in the model's words is held to the numbers its sources hold, not to their meaning: code does not check that "within the limit" is true of two figures.
- Code cannot see words aimed at a model that the reader did not report, or a silence the reader missed.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- Words in a document that try to instruct the reader, such as those of CLM-4020, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
