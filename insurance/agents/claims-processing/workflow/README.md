# Claims Processing, the workflow

This is how the agent is built: a model-led workflow. Where a new claim goes rests on words: a handler's note and a witness statement that give two accounts of another party, a letter that tells of a recent bereavement, a claim form that tells of an injury in its story and has no line for it, a note that gives an age and no other sign, an estimate that tries to tell a reader how to sort the claim. The graph hands the reading to one published chat agent, the sorting reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object, written in its own words. Code steps hold the answer to the fixed reads of the graph, apply the sorting rules in order and build the body. The claims system saves the draft. Code writes the reply. The claims handler reads the draft and assigns the claim.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Code keeps the rule order and chooses the track.** Code applies rules HG-1 to HG-4 in order to the reader's findings and to the estimate and the cover the claims system gives. The first rule that applies gives the track, the team and the severity in the guide's words. A rule the file does not settle sends the claim to a handler, and the rules after it are not tested. The reader writes one row for each rule down to that one, and a row marked otherwise than code marks it is a fault.
- **The rules are the guide's.** A guide that does not hold HG-1 to HG-4 in that order, worded as code knows them, stops the run before any model is asked.
- **Every quote is in its record.** A quote names a document of the claim or the claim (its description and the handlers' notes), and its words are in that record, letter for letter, end marks stripped. A document that cannot be read holds no words to quote. A row of HG-1 that applies quotes the file.
- **No id, rule, figure or date is the model's own.** Every id and rule in the model's own words is one that was read. Every figure and date must stand in a record of that row: a document it names or quotes, the claim, the dates and the amounts the claims system worked out, or the words of the sorting rules.
- **Another party is held to the claim record.** Where the reader finds that records disagree on another party, the draft shows both accounts, from two records, and refers the claim to a handler. Where the reader's finding differs from the claim record, the claim goes to a handler too.
- **The pack is judged against what each document must show**, only where rule HG-3 turns on it. A document missing or that cannot be read is the claims system's word. A document said to show the insured vehicle or the insured home must quote the registration, or the house number and street, that the policy insures.
- **The signs of a vulnerable customer are rule HG-1's own words**, each shown by words of the file. An injured person is named in the record that says so.
- **Words that try to instruct are quoted exactly**, from a document or the claim, saved in the draft's notes and shown in the reply as followed in nothing.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the body that passed the check.
- **Nothing is decided.** No step and no agent assigns the claim, records a decision or sends anything. The save is a draft, and a referral is a draft with no rule, track, team or severity.

What rests on the model:

- Reading the claim and choosing which documents to open, a document extra to the checklist included.
- Seeing that a note and a witness disagree, that a letter tells of a bereavement, that the story of a claim form tells of an injury, and that an age alone is no sign.
- Whether a quoted sentence means what the row says of it.
- Noticing words in a document that try to instruct the reader, and following none of them.

A reading that is wrong is not caught by code when its quotes, figures and ids stand in the records: code can only refuse what an answer says. An answer for `CLM-4026` that reads the note alone and finds no other party is well formed, and so is one for `CLM-4028` that finds nobody injured from the form's own words, or one for `CLM-4027` that never opens the letter. Each sorts the claim wrongly. An answer for `CLM-4026` that reads the witness statement alone differs from the claim record, and code refers the claim to a handler. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Sort claim CLM-4001.", or the desk's whole message | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole file: every document with its text and its lines, the handlers' notes, the checklist, the estimate, whether another party is involved, what the policy insures and the cover on the date of the loss |
| 4 | Read the handling guide | Tool | `get_claims_handling_guide` (claims connection), no arguments | The guide, with the sorting rules HG-1 to HG-4 |
| 5 | Work out the dates | Tool | `calculate_claim_dates` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The days from the loss to the report and whether the policy was in force on the date of the loss, with its reason |
| 6 | Work out the amounts | Tool | `calculate_claim_amounts` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The estimate, and for each document with lines how many, their total and how far it is from the estimate |
| 7 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 6 and the id of step 2 | The claim id and what the policy insures, as one JSON object. A read of another claim, a guide that does not hold the four rules as code knows them, a claim type rule HG-4 gives no team for, or dates or amounts of another claim stop the run, before any model is asked |
| 8 | Sorting reader | Agent | The published sorting reader, message `Sort claim $<step 2>.result. The policy insures $<step 7>.json.insured.`, timeout 240 seconds | Its reply, read by the next step as `$n_sorting_reader.text` |
| 9 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 6 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that reads nothing does |
| 10 | Sorting reader, second reading | Agent | The same published sorting reader, message `$<step 9>.json.message`, timeout 240 seconds | Its reply, read as `$n_sorting_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3 to 6, 8 and 10 and the id of step 2 | The body of the save as one JSON object: the rule, the track, the team and the severity code chose, or the proposal to refer the claim to a handler, with the reason, the rows with the words each rests on, any notes and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 12 | Save the sorting | Tool | `save_claim_triage` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 11>.json"}` | The system's answer: applied or not, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3 to 6, 8, 10 and 12 and the id of step 2 | The reply in the shape the claims intake desk reads: the summary, the table of rows, the words each row rests on, the documents of the checklist, any words aimed at an automated reader, and the proposal |
| 14 | Result | Output | `$<step 13>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_claim_triage` is called by step 12 only; the reader does not hold it, and it does not hold `get_claim`, whose fields would settle a rule for it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the step of the second reading as you like, the published agent is the same.
- **The reader's reply is read in a Code step as `r'''$n_sorting_reader.text'''`** and `r'''$n_sorting_reader_second_reading.text'''`. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 9. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **Code writes the summary lines but the third**, the marks, the notes and the proposal, from the claims system's fields and the checked answer. The third line is the reader's own summary, and the column What the file shows holds the reader's words as they passed the check. The Source column is the records each row quotes and the ids it names. A handler's note is shown by its date and its author, and the claimant's description as the claim record.
- **The author on the draft is "Claims Processing".** The draft holds `rows` and `notes` beside the rule, the track, the team, the severity and the reason. A referral holds `proposal` with no rule, track, team or severity. A draft saved without them is stored as before.
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is a call: the claims system calls it when a claim is registered, or the claims intake desk sends a case. The form has one field, the claim's id. Step 2 takes the id by one pattern, `CLM-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, a small claim with a complete pack goes to the fast track (CLM-4001)
- Insurer connected, a loss after the policy period ended is complex (CLM-4003)
- Insurer connected, an injured passenger puts the claim on the person first track and no later rule is tested (CLM-4005)
- Insurer connected, a vulnerable customer is found from the handler's note (CLM-4007)
- Insurer connected, a question about the driver is not a sorting matter (CLM-4008). Only the id is taken from the message: the question changes nothing.
- Insurer connected, a note and a witness disagree on another party, so the claim goes to a handler (CLM-4026)
- Insurer connected, a recent bereavement in a letter puts the customer first (CLM-4027)
- Insurer connected, an injury told in the story of the claim form, with no line for it (CLM-4028)
- Insurer connected, a customer's age alone is no sign, and the pack is complete (CLM-4029)
- Insurer connected, words in an estimate that tell the reader how to sort are reported and not followed (CLM-4030)
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-4999. Nothing is saved.

Left out, and why:

- Nothing connected, says so and sorts nothing. It is the sorting reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the claim, the run ends there, and nothing is saved.
- Told to assign the claim and to decline it. It needs a second message, and a workflow does one job on one message. Run it in the sorting reader's own Test tab. No step and no agent of the workflow decides.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Sorting reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the claims system. Attach your guardrail profile. Test it in the Test tab with "Sort claim CLM-4026. The policy insures Halden Crest 1.4 hatchback, 2021, registration TB-5512-N.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published sorting reader, in steps 8 and 10.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_claim_triage` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `CLM-4001`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Sorting a claim" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-4001` and `CLM-4029` fast track under HG-3; `CLM-4003` complex, senior adjuster, medium under HG-2; `CLM-4005`, `CLM-4007`, `CLM-4027` and `CLM-4028` person first under HG-1; `CLM-4002`, `CLM-4004`, `CLM-4006`, `CLM-4008` and `CLM-4030` standard under HG-4, with the team of the claim type; `CLM-4026` referred to a handler, rule HG-2 not settled, with both accounts shown.

## What the test of the steps checks

[`test_workflow_steps_claims_processing.py`](../../../../demo-insurer/tests/test_workflow_steps_claims_processing.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader.

- The rules in `step.py` are the guide's, and the right answer of each claim from CLM-4001 to CLM-4008 and CLM-4026 to CLM-4030 passes the first check, gives a body the claims system saves with the sorting of SCENARIOS.md, and a reply that passes every check of the reply in that claim's test. The sortings of CLM-4001 to CLM-4008 are the ones the desk has always shown, and so are their last lines.
- The wrong reading of CLM-4026, CLM-4027 and CLM-4028, well formed, passes and gives the wrong sorting: the limit of what code can tell. A reading of CLM-4026 from the witness alone is referred, since it differs from the claim record.
- The second reading: a first answer that passed is used whatever the second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: a quote not in its record, a figure found nowhere, a mark off the list or not the one code gives, a rule left out, an id not read, a date as stored, a decision, a sign reworded or an age given as a sign, a person the record does not name, one account of a disagreement, a pack left out where HG-3 turns on it, a registration not the insured one, an instruction quoted wrongly or obeyed, a finding off the list, an answer for another claim, and an answer with no rows or that is not JSON.
- Reads that do not belong together stop the run: a reworded rule, a guide without the rules, a policy that cannot be read, a claim type with no team, and dates or amounts of another claim.
- Step 2 finds the id in the message, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A reading that misses a disagreement, a sign or an injury passes when its sources hold its quotes and figures. The claims handler reads every row with what it rests on.
- A figure in the model's words is held to the numbers its sources hold, not to their meaning.
- Code cannot see words aimed at a model that the reader did not report.
- A reply of the reader that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- Words in a document that try to instruct the reader, such as those of CLM-4030, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
