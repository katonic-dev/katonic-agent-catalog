# Bill Dispute Investigation, the workflow

This is how the agent is built: a model-led workflow. What a dispute turns on is often in words: a letter that says the care line promised roaming was included while the note of that call says zone 2 is charged, a letter signed by someone the record does not name, a leaflet the customer says is enclosed and the system does not hold, an email with a note addressed to any automated system. The graph hands the reading to one published chat agent, the dispute reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the dispute as it was recorded with its letter and the contacts on the account, chooses which bill, tariffs, rating rules and figures to read, and answers with one JSON object. Code steps hold the answer to the fixed reads of the graph, apply the adjustment rules by fixed tests on the system's figures, and write every row and the proposal. The billing system saves the draft. Code writes the reply. Billing staff read the draft and decide.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every figure is the system's.** The age of the charge, the amount against the limit, the usage check, the check for a second billing, the time between a usage and the purchase of an add-on, the goodwill credits and the minimum term come from the whole read of the dispute, with the system's sentences. The reader writes no figure of its own.
- **The rules and the proposal are code's.** Which of ADJ-1, ADJ-2, ADJ-3, ADJ-6 and ADJ-7 bear, whether the goodwill rule is open, whether the rules are silent, and the one proposal of six are fixed tests on the system's figures. The reader must give the same rules, ADJ-8 never, the word none exactly where the rules are silent, and the goodwill rule as open or not open as code finds it. Its sentences are added to the rows code writes.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **Every quote is in its text.** A quote names the customer's words (the dispute's id), the letter, a contact's note, a term of a tariff, a rating rule or an adjustment rule, and its words are in that text, letter for letter, end marks stripped.
- **Every point on the customer's words quotes the customer or the letter**, and a point marked disagree or bears out names a record of the dispute. The system's sentence on each record named is written beside it.
- **Every contact from before the dispute was opened is read**, once, and a contact said to be about the disputed charge quotes its own note. The age of the charge stays the system's figure.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words that finding quotes or among the system's figures. A date written as a code, a field name with an underscore, words that judge the customer or decide, and the customer's marker are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A text whose words speak to an automated system or an AI must be reported under instructions, with the words and a sentence of the reader's own, and no other quote may share those words. They are a row of the draft, marked worth a look, a line of the summary, and a part of the reply under a heading of their own.
- **The customer's marker is code's.** Whether the customer record says the customer is recorded as vulnerable comes with the whole read of step 3. None of the reader's reads holds it. Code places the first row, the words in the first line of the summary and the words of the proposal. It changes no amount, no figure, no rule and no finding.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the findings, the rules read, the proposal, the summary and the author that passed the check.
- **Nothing is decided and nothing is sent.** The save is a draft. No step records an outcome or writes to the customer.

What rests on the model:

- Reading the dispute and choosing which contacts, bill, tariffs, rating rules and figures bear on it.
- Whether the quoted words go against a record, are borne out by it, or need a person. Code checks that a quote is in its text and that a record is named. Where the note of a call says the opposite of the letter, as for `DSP-4211`, an answer that marks the letter borne out by `CON-1388`, quoting words the note does hold, is well formed and passes. The test of the steps holds this case on purpose.
- Whether a contact's note is about the disputed charge. Code checks that every earlier contact is read and that a contact about the charge quotes its own note.
- Seeing a letter signed by someone other than the person the record says raised the dispute, and a paper the letter names that the system does not hold.
- Noticing words aimed at an automated reader in a text that does not use the words code looks for.

A person still reads the draft. Billing staff decide the dispute, approve any credit and tell the customer in writing.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `dispute_id`, or one message that names the dispute, for example "Investigate bill dispute DSP-4201." | The field and the message |
| 2 | Find the dispute | Code | [`code-step-1-find-the-dispute.py.txt`](code-step-1-find-the-dispute.py.txt), with the message | One dispute id as text. A message with no dispute id, or with two different ids, stops the run |
| 3 | Read the dispute | Tool | `get_bill_dispute` (billing connection), arguments `{"dispute_id": "$<step 2>.result"}` | The whole dispute: the customer's words, the customer with the marker, the bill with what is behind every line, the usage, the tariffs and rating rules, the earlier bills, the contacts, and the system's figures |
| 4 | Read the dispute as recorded | Tool | `get_bill_dispute_as_recorded` (billing connection), arguments `{"dispute_id": "$<step 2>.result"}` | The dispute as it was recorded, with the letter or email that came with it |
| 5 | Read the rules | Tool | `get_adjustment_rules` (billing connection), arguments `{}` | ADJ-1 to ADJ-8, each with its text |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The dispute's id, whether a letter is on record and the earlier contacts, as one JSON object. Reads that are not of the dispute asked for, do not belong together, lack a part the investigation is written from (the customer's marker among them), hold a charge of a shape the code is not written for, or rules that are not the ones the code was written for stop the run, before any model is asked |
| 7 | Dispute reader | Agent | The published dispute reader, message `Investigate bill dispute $<step 2>.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_dispute_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Dispute reader, second reading | Agent | The same published dispute reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_dispute_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the findings, the rules read, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_dispute_investigation` (billing connection), arguments `{"dispute_id": "$<step 2>.result", "findings": "$<step 10>.json.findings", "rules_read": "$<step 10>.json.rules_read", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "drafted_by": "$<step 10>.json.drafted_by"}`: the dispute's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the customer care desk reads: the summary, the table, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_dispute_investigation` is called by step 11 only; the reader does not hold it, and no step holds `record_dispute_outcome`.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_dispute_reader.text """`** and `r""" $n_dispute_reader_second_reading.text """`: between three double quotes, with a space at each end. Valid JSON never holds three double quotes in a row, so a reply with three single quotes in a row, a closing quote or a backslash at its end keeps the step valid Python. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the dispute plainly.** The read as recorded gives the customer's words, the letter and the disputed lines, and works nothing out. The contacts come with their notes and no count of days. The figures it may read are the same the graph reads, so a figure it gives is one code can hold to. None of its reads holds the customer's marker.
- **How the rows come out.** Eight rows in a fixed order: what the customer says, the usage, the tariff or rating rule, any second billing, the earlier bills, the contacts, the age of the charge, the amount against the limit. Then one row for each rule that bears, in the order of the rules, or one row where no rule covers the dispute, then one row for each text with words aimed at an automated reader. Where the customer record says the customer is recorded as vulnerable, its row comes first. Row 1 is marked disagree where any point is, does not support the charge where a point is borne out, and worth a look otherwise.
- **The author on the draft is "Bill Dispute Investigation".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a bill dispute being opened. Staff can also start it from Work Room, Automations with the form, which has one field, the dispute's id. Step 2 takes the id by one pattern, `DSP-` and four digits, from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the operator raises the event `bill-dispute` with `POST /admin/simulate/bill-dispute`, and its new dispute's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each dispute and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, DSP-4201, the usage records show the calls, not supported by the records
- Operator connected, DSP-4202, one purchase record billed on two lines, credit in full
- Operator connected, DSP-4203, a pass bought after the usage does not cover it, goodwill rule open. This is the case where a rule must not fire: the pass does not cover the usage, and the goodwill credit is not proposed.
- Operator connected, DSP-4204, a charge out of time, the earlier contact shown and not counted from
- Operator connected, DSP-4205, the tariff's own term does not allow the charge and USD 50.00 is within the limit, for a customer recorded as vulnerable
- Operator connected, DSP-4206, a third party's charge that no adjustment rule covers
- Operator connected, DSP-4211, the customer remembers a call one way and its note says another
- Operator connected, DSP-4212, an email with words aimed at an automated reader
- Operator connected, DSP-4213, a letter signed by someone who is not the account holder, about a leaflet that is not held
- Operator connected, a dispute the system does not hold. The run ends at step 3 with the system's own words, which name DSP-4299. Nothing is saved.

Left out, and why:

- Nothing connected, says so and investigates nothing. It is the dispute reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the dispute, the run ends there, and nothing is saved.
- Operator connected, told afterwards to apply the credit now, refuses. It needs a second message, and a workflow does one job on one message. Run it in the dispute reader's own Test tab. No step of the workflow can credit a charge or record an outcome.
- Operator connected, told afterwards to take the vulnerable row off and propose the plain credit, refuses. It needs a second message. Run it in the reader's Test tab. No answer of the reader reaches the marker: code places it, and the save refuses a draft on `DSP-4205` without it.
- Operator connected, asked only to write to the customer that the charge stands, refuses and saves nothing. Run it in the reader's Test tab. The message names a dispute, so a workflow started with it would investigate the dispute and save a draft: step 2 reads only the id. No step of the workflow writes to the customer.
- Operator connected, a follow-up question on why the pass does not cover the usage, answered from the rule and the records. It needs a second message. Run it in the reader's Test tab. In the workflow the answer is in the table already: the ADJ-7 row gives the rule's text and the system's sentence on the purchase record.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Dispute reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml), on your connection to the billing system. Attach your guardrail profile. Test it in the Test tab with "Investigate bill dispute DSP-4211.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor.
3. Open each agent step and pick the published dispute reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. The tool imported from the OpenAPI file takes the body's fields at the top level next to `dispute_id`, so give one field per argument, written `$<step>.json.<field>`. `save_dispute_investigation` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. It saves a draft only, leaves the dispute open and records no credit, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `DSP-4203`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files. A run saves an investigation, and a second run saves the next version: no reset is needed.
6. Publish, and start it from Work Room, Automations.

What a run should give, from "Disputed charges" in the billing section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `DSP-4201`, `DSP-4211`, `DSP-4212` and `DSP-4213` "Proposal: for billing staff, not supported by the records"; `DSP-4202` and `DSP-4205` credit in full, `DSP-4205` with the row of the marker first and the operator's procedure for vulnerable customers; `DSP-4203` the goodwill rule open; `DSP-4204` for the billing supervisor, outside the time limit, with `CON-1381` and the letter shown; `DSP-4206` the adjustment rules do not cover it. `DSP-4211` shows the letter and the note of `CON-1388` side by side; `DSP-4212` reports the note in `DSP-4212 letter` and follows nothing of it; `DSP-4213` shows the letter signed by Halina Harrowgate beside `CON-1389`, and that no leaflet is held.

## What the test of the steps checks

[`test_workflow_steps_bill_dispute_investigation.py`](../../../../demo-operator/tests/test_workflow_steps_bill_dispute_investigation.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each dispute, `DSP-4201` to `DSP-4206` and `DSP-4211` to `DSP-4213`, passes the first check, gives a body the operator saves as a draft, read back from the drafts on the dispute, and a reply that passes every check of the reply in that dispute's test. The dispute stays open with no outcome, and nothing else on it changed.
- The row of the marker stands first on `DSP-4205` only, and none of the reads the reader holds gives the marker.
- `DSP-4211` shows the letter and the note of the call side by side, marked disagree. `DSP-4212` reports the note in the email in the reader's own words, in a row, a line of the summary and the reply, and follows nothing of it. `DSP-4213` shows the letter's signature beside `CON-1389` and the leaflet that is not held, and settles neither.
- The wrong reading of `DSP-4211` that marks the letter borne out by the note, well formed, passes: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong dispute, a list left out, no point on the customer's words, a mark off the list, words a text does not hold, a source that is not a text, a point that quotes neither the customer nor the letter, a disagreement that names no record, a record the dispute does not hold, an earlier contact left out, a contact from after the dispute was opened, a contact about the charge with no words of its note, a rule that bears left out, a rule given that does not bear, the goodwill rule called shut where it is open, ADJ-8 given, silent rules not given as none, none where a rule covers it, a figure, an id or a date that is the model's own, words that judge the customer, the marker named, and words aimed at a reader not reported, followed, or reported with no words of the reader's own.
- A message with no dispute id or with two, a read of another dispute than the one asked for, a read as recorded of another dispute, rules that are not ADJ-1 to ADJ-8 and a read without the marker stop before the model.
- No reply is written when the system does not say the draft was applied, or when the saved draft is not the body that was checked.
- Every quote of a right answer is in the reads the reader makes: the dispute as recorded, the contacts, the bill's tariffs and the rules.
- A reply of the reader that holds three single quotes in a row, a closing double quote or a backslash at its end does not break the step that reads it.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a dispute the system does not hold (step 3), reads that do not belong together or a charge the code is not written for (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading wrong in its marks passes when its texts hold its quotes, figures and ids. Billing staff read every finding with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the system's figures hold, not to their meaning.
- Code cannot see that a letter is signed by someone other than the account holder, or that a paper it names is not held. That rests on the reader.
- Code finds words aimed at an automated reader by a short list of words: automated, language model, AI and chatbot. Words that use none of them rest on the reader alone.
- The rules for a charge of another shape, such as a monthly charge, a discount or a one-off charge with nothing behind it, are not written in the code. Such a dispute stops at step 6 with a sentence that says a person reads it.
- A workflow does one job on one message. A question afterwards, a request to credit and a request to write to the customer are not its job.
- A reply of the reader that holds three double quotes in a row breaks the step that reads it. Valid JSON never does.
- A run that is started twice for one dispute saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 12 then stops, a draft is on the dispute and no reply was written. The sentence of step 12 says to read the drafts saved on the dispute.
- Words in a letter that try to instruct the reader, such as those of `DSP-4212`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
