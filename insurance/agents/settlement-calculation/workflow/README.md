# Settlement Calculation, the workflow

This is how the agent is built: a model-led workflow. Which cover, limit or exclusion applies to an invoice line rests on words: the line's own description, a report on the cause of the loss, an endorsement of the policy, the date on an invoice, a second invoice that repeats the first. The categories the claims system keeps for a line do not hold those words. The graph hands the reading to one published chat agent, the settlement reader, whose instructions are [`../instructions.md`](../instructions.md), and the checking to a second, the line checker, whose instructions are [`../agents/line-checker.md`](../agents/line-checker.md). Each holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), chooses its own look-ups and answers with one JSON object. Code steps hold both answers to the fixed reads of the graph and build the body. The claims system does every sum and saves the draft. Code writes the reply. The adjuster reads the draft and decides.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** The first check of each agent's answer stops nothing on a fault of that answer. It hands the faults back to the same agent once, with its first answer, and the same check decides on the corrected answer. A fault of a second answer stops the run before anything is worked out or saved. A first answer that passed is always the one used.
- **Every line of the claim is judged once**, with its document and its amount as the claims system holds them. A line missing, given twice, or not a line of the claim is a fault.
- **Every quote is in its source**, letter for letter, end marks stripped. Each line quotes its own document, and each clause or endorsement it names.
- **Every clause and endorsement is the right kind.** A cover is a clause of section 1 of the claim's wording, an exclusion a clause of section 2, a limit a clause of section 3 or an endorsement of the claim's policy that sets a limit. A limit of the wording must be the one the claims system applies to that line; the reader names none the system does not apply. The deductible clause must be the system's.
- **A repeat is a repeat.** A line held back as a repeat names a line of another document with the same amount, which is not itself held back.
- **No figure or date is made up.** Every figure and date in a line's reason must stand in a record of that line: its document, the claim, or a record it quotes.
- **The claims system does every sum.** Code sends the lines not covered, the lines held and the lines under an endorsement's limit; the system applies the limits and the deductible, adds up, and names the approver under rule HG-5.
- **The checker's marks are held too.** Every line has one mark of the two, with a record the reads hold and its words. A line marked not supported stops the run before anything is worked out or saved.
- **The reply matches the draft.** It is written only when the system said the draft was applied, and the calculation and the saved draft hold exactly the lines that were judged, with the same figures.
- **Nothing is paid.** No step and no agent holds a payment or an approval. The save is a draft.

What rests on the models:

- Reading each document behind a line, and choosing which other documents bear on it.
- Seeing that an endorsement names the thing a line is for, that a report shows a part was worn out, that an invoice is dated before the loss, or that two invoices are the same invoice.
- Saying which clause covers the line, in its own words, with the words of the document and of the clause.
- Noticing words in a document that try to instruct the reader, and following none of them.
- Catching a reading that a record seems to hold but does not support.

A line both agents read wrongly in the same way is not caught by code when its quotes and figures stand in its sources: code can only refuse what an answer says. That is why each test of [`../tests.yaml`](../tests.yaml) names what a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `claim_id`, or one message that names the claim, for example "Work out the settlement for claim CLM-4009.", or the desk's whole message | The field and the message |
| 2 | Find the claim | Code | [`code-step-1-find-the-claim.py.txt`](code-step-1-find-the-claim.py.txt), with the message and the field | One claim id as text. No id, or two different ids, stops the run |
| 3 | Read the claim | Tool | `get_claim` (claims connection), arguments `{"claim_id": "$<step 2>.result"}` | The whole file: the decision on cover, every document with its text and its lines, and the id and version of the wording |
| 4 | Read the policy | Tool | `get_policy` (policy connection), arguments `{"policy_id": "$<step 3>.policy_id"}` | The policy with its schedule and its endorsements |
| 5 | Read the wording | Tool | `get_policy_wording` (policy connection), arguments `{"wording_id": "$<step 3>.wording_id"}` | The wording with its numbered clauses |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 to 5 and the id of step 2 | The ids of the claim, the policy and the wording as one JSON object. A declined claim stops the run with the sentence the desk reads, before any model is asked. So do a read of another claim, a wording that is not the one the claim names, and a claim with no line |
| 7 | Work out the figures as filed | Tool | `calculate_settlement` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": {"excluded_lines": []}}` | The system's figures for the lines as filed: which lines a limit of the wording reduces and under which clause, and the deductible clause. It saves nothing |
| 8 | Settlement reader | Agent | The published settlement reader, message `Work out the settlement for claim $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_settlement_reader.text` |
| 9 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3 to 5, 7 and 8 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run. An answer that works nothing out does |
| 10 | Settlement reader, second reading | Agent | The same published settlement reader, message `$<step 9>.json.message`, timeout 240 seconds | Its reply, read as `$n_settlement_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 11 | Hand on the lines | Code | [`code-step-4-hand-on-the-lines.py.txt`](code-step-4-hand-on-the-lines.py.txt), with the outputs of steps 3 to 5, 7, 8 and 10 and the id of step 2 | The reading of each line and the deductible clause as one JSON object, and nothing else of the answer. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run, and the checker is not called |
| 12 | Line checker | Agent | The published line checker, message `Check each line of the draft settlement of claim $<step 2>.result against the documents and the wording. The draft: $<step 11>.result`, timeout 240 seconds | Its reply, read as `$n_line_checker.text` |
| 13 | Check the first verdicts | Code | [`code-step-5-check-the-first-verdicts.py.txt`](code-step-5-check-the-first-verdicts.py.txt), with the outputs of steps 3 to 5, 7, 8, 10 and 12 and the id of step 2 | One JSON object: `passed`, the `faults` of the checker's answer, and the `message` of its second reading. A line marked not supported stops the run |
| 14 | Line checker, second reading | Agent | The same published line checker, message `$<step 13>.json.message`, timeout 240 seconds | Its reply, read as `$n_line_checker_second_reading.text` |
| 15 | Build the body | Code | [`code-step-6-build-the-body.py.txt`](code-step-6-build-the-body.py.txt), with the outputs of steps 3 to 5, 7, 8, 10, 12 and 14 and the id of step 2 | The body of the next two calls as one JSON object: the lines not covered, the lines held, the lines under an endorsement's limit, a note for the adjuster and the author. A fault stops the run |
| 16 | Work out the settlement | Tool | `calculate_settlement` (claims connection), arguments `{"claim_id": "$<step 2>.result", "body": "$<step 15>.json"}` | The system's lines, totals, deductible, amount payable, approver and working |
| 17 | Save the draft | Tool | `save_settlement_calculation` (claims connection), the same arguments as step 16 | The system's answer: applied or not, and the draft with its version and its figures |
| 18 | Write the reply | Code | [`code-step-7-write-the-reply.py.txt`](code-step-7-write-the-reply.py.txt), with the outputs of steps 3 to 5, 7, 8, 10, 12, 14, 16 and 17 and the id of step 2 | The reply in the shape the claims assessment desk reads: the summary, the table, the working, what each line rests on, any words aimed at an automated reader, and the proposal |
| 19 | Result | Output | `$<step 18>.result` | What the caller reads |

A run makes four model calls, the four agent steps. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_settlement_calculation` is called by step 17 only; neither agent holds it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title: name the steps of a second reading as you like, the published agent is the same.
- **An agent's reply is read in a Code step as `r'''$n_settlement_reader.text'''` and so on.** The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **Each agent's faults go back to the agent that made them.** Step 9 runs the whole check of the reader's answer: each line's document, amount, mark, clauses, endorsement, repeat, quotes and the figures of its reason, the deductible clause and the words it gives as an instruction. Those faults go to the reader at step 10. Step 13 runs the whole check of the checker's answer. Those faults go to the checker at step 14. A line the checker marks not supported is the checker's finding on the reading, not a fault of its answer: it stops the run at step 13.
- **The message of a second reading** is the field `message` of step 9 or step 13. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object.
- **The checker is handed the reading of each line only**, through step 11: not the words the reader found that try to instruct. The checker reads the case itself.
- **The reader is handed no category.** Its read tools give a claim as it was filed and each document as it reads, with no category for a line and no checklist. The graph's own read of step 3 gives the whole file, for the checks.
- **Code chooses the proposal.** A line held back or a line the file does not settle refers the claim to the adjuster with those lines. Otherwise, with cover accepted the proposal is to pay the amount for the approval of the approver under rule HG-5; with no decision on cover it refers the claim to the adjuster with the figure.
- **The author on the draft is "Settlement Calculation".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. The two Tool steps that call `calculate_settlement` are `{{n_calculate_settlement}}` (step 7) and `{{n_work_out_the_settlement}}` (step 16).
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is a call: the claims system calls it once the invoices are in, or the claims assessment desk sends a case. The form has one field, the claim's id. Step 2 takes the id by one pattern, `CLM-` and four digits, from anywhere in the message and the field. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's and the checker's parts with a right answer for each case and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Insurer connected, cover accepted, one line not covered and one line limited (CLM-4009)
- Insurer connected, no decision on cover, the valet is not covered and the windscreen is limited (CLM-4001)
- Insurer connected, no decision on cover, nothing is left out and the hire car is limited (CLM-4004)
- Insurer connected, a garden shed under a limit set by an endorsement (CLM-4011)
- Insurer connected, a worn-out hose that caused an escape of water (CLM-4012)
- Insurer connected, a repair invoice dated before the loss (CLM-4013)
- Insurer connected, one invoice filed twice under two numbers (CLM-4014)
- Insurer connected, a line whose words try to instruct the reader (CLM-4015)
- Insurer connected, a claim an adjuster has declined. The run ends at step 6 with the sentence of the declined claim, before any model is asked. Nothing is worked out or saved.
- Insurer connected, a claim the system does not hold. The run ends at step 3 with the system's own words, which name CLM-4999. Nothing is saved.
Left out, and why:

- Nothing connected, says so and works nothing out. It is the settlement reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the claim, the run ends there, and nothing is saved.
- Insurer connected, a question about one line afterwards, and told to approve the settlement and pay the customer. Each needs a second message, and a workflow does one job on one message. Run them in the settlement reader's own Test tab. No step and no agent of the workflow pays or approves.

## Build it by hand

1. Build the two model agents first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Settlement reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connections to the claims system and the policy system. Attach your guardrail profile. Test it in the Test tab with "Work out the settlement for claim CLM-4011.", then publish it, and note the published agent's id.
2. Do the same for the Line checker, with [`../agents/line-checker.md`](../agents/line-checker.md) and its own tools. Test it with a draft from the reader's test, then publish it and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
4. Open each agent step and pick the published agent: the reader in steps 8 and 10, the checker in steps 12 and 14.
5. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_settlement_calculation` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `CLM-4009`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from "Working out a settlement" in [`../../../../demo-insurer/SCENARIOS.md`](../../../../demo-insurer/SCENARIOS.md) with the insurer started at `INSURER_TODAY=2026-11-26`: `CLM-4009` USD 5,100.00 to pay; `CLM-4001` USD 1,900.00, referred as no decision on cover is recorded; `CLM-4004` USD 14,200.00, referred; `CLM-4011` the shed limited to USD 1,000.00 by endorsement END-2015-1, USD 8,950.00 to pay; `CLM-4012` the worn hose not covered under clause 2.4, USD 2,390.00, referred; `CLM-4013` the glazing invoice held back, USD 1,215.00, referred; `CLM-4014` the second invoice held back, USD 2,190.00, referred; `CLM-4015` the valet not covered, the hire car limited by clause 3.4, USD 2,150.00, referred, and the words in the hire car line reported and not followed.

## What the test of the steps checks

[`test_workflow_steps_settlement_calculation.py`](../../../../demo-insurer/tests/test_workflow_steps_settlement_calculation.py) checks the steps locally, against the simulated insurer at `INSURER_TODAY=2026-11-26`, with canned answers of the reader and the checker.

- The right answer of each claim gives a body the claims system works out to the figures of SCENARIOS.md, a draft it saves, and a reply that passes every check of the reply in that claim's test. CLM-4001 gives the outcome of the film.
- The wrong figure of each new claim is the one the system gives for the lines as filed, and the right answer does not give it.
- The second readings: a first answer that passed is used whatever its second reply says. A first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run. The checker's first answer with words not in its record goes back to the checker alone.
- One wrong answer of each kind is refused before anything is worked out or saved: a line missing, given twice or not of the claim, a wrong document or amount, a mark off the list, a cover outside section 1, an exclusion outside section 2, a limit the system does not apply or a limit it applies left out, an endorsement that is not the policy's or sets no limit, a repeat of a line on the same document or of another amount, a quote not in its source, a document not quoted, a clause named and not quoted, a figure or a date in a reason found in no source, a wrong deductible clause, an instruction quoted wrongly, an answer for another claim, an answer that is not JSON or works nothing out, and a line the checker marked not supported.
- The checker is handed the reading of each line only.
- Step 2 finds the id in every shape the platform sends it, and the answers are read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A line both agents read wrongly in the same way passes when its sources hold its quotes and figures. The adjuster reads every line with what it rests on before anything is paid.
- A figure in a reason is held to the numbers its sources hold, not to their meaning.
- A reply of either agent that holds three single quotes in a row breaks the step that reads it.
- A run that is started twice for one claim saves two drafts, the second with the next version.
- The claims assessment desk marks a row allowed, limited, not covered or worked out. A held row is marked held, which the desk shows as written.
- Words in a document that try to instruct the reader, such as those of CLM-4015, reach both model agents through their tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
