# Enterprise Quote Preparation, the workflow

This is how the agent is built: a model-led workflow. A business customer's requirement arrives as documents, not as tidy lines: an email, a site list or a request for quote attached to it, the customer's own supplier request form, and sometimes a note the account manager wrote after a call. What the quote must say rests on what those documents ask: a site list that gives one site another speed than the email, a discount the customer calls agreed and the account manager's note does not record, a site in a request for quote that nobody keyed, a right to end early that no price rule offers, a form whose words speak to an automated reader. The graph hands the reading to one published chat agent, the quote reader, whose instructions are [`../instructions.md`](../instructions.md). It holds the plain read tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), reads the requirement as it was received, reads the price rules, checks each address with the inventory, and answers with one JSON object. Code steps hold the answer to the three fixed reads of the graph, and write every row, every price, the points, the summary and the proposal from the system's own fields. The business system saves the draft. Code writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent). The variable syntax follows the same conventions as the insurance pack: see [Coverage Check's workflow](../../../../insurance/agents/coverage-check/workflow/README.md).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **Every keyed line has one row, in order, marked from the system's standing.** The reader's word on each line's serviceability must be the inventory's: a reading of confirmed for line 1 of `REQ-4608`, whose address takes at most 300 Mbps, is refused. The row gives the address record's id, the access, the top speed, the lead time and the access site as the record gives them, or "address not found" with the address as written.
- **Every price and total is the system's sentence.** The monthly price cell is the system's working for the line, and a line that is not priced gives the system's reason. The summary gives the system's sentences for the totals and how many lines they cover. Code adds up nothing and applies no factor.
- **A term the price rules do not price is found by code.** Where the system gives a line no term factor, a row names the term and is marked rules silent. The reader is not asked.
- **Every quote is in its document.** A quote names a document of the requirement by its number, and its words are in it, letter for letter, end marks stripped, between 3 and 300 characters.
- **Every point rests on the customer's own words.** Each line's reading and each finding must quote a document of the customer. A note of the account manager is shown beside the customer's words, never alone: a discount that rests only on the note of `REQ-4610` is refused.
- **A discount's words speak of a discount, and a service level's of a service level.** A keyed line said to differ is a line the requirement holds, on a field of a closed list. Where the field is the speed or the term, code reads the figure in the quoted words and refuses a finding where no quote gives another figure than the line is keyed with.
- **A site no line holds is not a keyed site.** A finding of a site no line holds whose words name the street of a keyed line is refused. The row is not priced, and the proposal asks the sales team to key it.
- **The proposal names the next step, chosen by code from the rows and the read.** It is the first of eight that fits: the discount to pass to the pricing desk; the term the price rules hold no factor for; an address to ask the customer about; a speed above what the address takes; which of the text and a keyed line holds; a site for the sales team to key; what the price rules do not offer; otherwise a decision on a quote with the pricing desk. None makes, approves or sends a quote, works out a discount or chooses for the customer. The business system's save refuses a proposal that is not the one its rows and its figures call for.
- **One second reading, and the same check.** The first check of the reader's answer stops nothing on a fault of that answer. It hands the faults back to the reader once, with its first answer, and the same check decides on the corrected answer. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used.
- **No id, figure or date is the model's own.** Every id in the reader's sentences is one the reads hold. Every figure stands in the words it quotes or among the records' figures: the keyed lines, the inventory's records of their addresses, the price rules and the documents. No price or total of the system is among them, so a discounted figure is refused. A date written as a code, a field name with an underscore, and the words of a quote approved or sent are refused.
- **Words aimed at an automated reader are reported and carry nothing.** A document whose words speak to an automated reader or an AI must be reported under instructions, in the reader's own words without five of theirs in a row, and no reading and no finding may rest on it. They are shown in the reply under their own heading and named in the summary.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the points, the proposal, the summary and the author that were checked.

What rests on the model:

- **Whether a document asks for something the lines do not show.** An answer that finds nothing in the documents of `REQ-4612` is well formed: it passes every check, no row for the right to end early is written, and the proposal is a decision on a quote. So is one that finds no discount in `REQ-4604`. Code checks what the reader quotes. It cannot see what the reader leaves out. The test of the steps holds this case on purpose.
- **Whether a note of the account manager records a discussion.** For `REQ-4604` and `REQ-4610` code shows the note the reader quotes, but cannot tell that a note says nothing of a discount.
- **Which kind a finding is.** Words that ask for a service level the rules do not offer could be named as something else the rules do not offer: the row is then marked not in the catalogue as well, with the customer's words, and does not name the two levels offered. The proposal is the same.
- Noticing words aimed at an automated reader in a document that does not use the words code looks for.
- What each reading says. Code holds its ids, quotes and figures, not its meaning.

A person still reads the draft. The account manager and the pricing desk approve the quote, the pricing desk decides a discount and a term the rules do not price, the account manager asks the customer what only the customer can answer, and the sales team keys a missing site.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the requirement, for example "Prepare the quote for requirement REQ-4604." | The message |
| 2 | Find the requirement | Code | [`code-step-1-find-the-requirement.py.txt`](code-step-1-find-the-requirement.py.txt), with the message | One requirement id as text. A message with no id, or with two different ids, stops the run |
| 3 | Read the requirement | Tool | `get_requirement` (business connection), arguments `{"requirement_id": "$<step 2>.result"}` | The whole requirement: the keyed lines, each line's serviceability and price, and the totals |
| 4 | Read it as received | Tool | `get_requirement_as_received` (business connection), arguments `{"requirement_id": "$<step 2>.result"}` | Each document word for word, with its number, kind, sender and time, and the lines as keyed |
| 5 | Read the price rules | Tool | `get_price_rules` (business connection), arguments `{}` | PX-1 to PX-8, with the service levels offered |
| 6 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | One JSON object: the requirement's id, its lines, the number of documents and the reader's `task`, the message the tests send. It stops when the reads are not the requirement asked for, do not hold the same lines, or lack a part the quote is written from, before any model is asked |
| 7 | Quote reader | Agent | The published quote reader, message `$<step 6>.json.task`, timeout 240 seconds | Its reply, read by the next step as `$n_quote_reader.text` |
| 8 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4, 5 and 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the reader's second reading. A fault does not stop the run |
| 9 | Quote reader, second reading | Agent | The same published quote reader, message `$<step 8>.json.message`, timeout 240 seconds | Its reply, read as `$n_quote_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Write the draft | Code | [`code-step-4-write-the-draft.py.txt`](code-step-4-write-the-draft.py.txt), with the outputs of steps 3, 4, 5, 7 and 9 and the id of step 2 | The body of the save as one JSON object: the rows, the points for the account manager and for the pricing desk, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second stops the run |
| 11 | Save the draft | Tool | `save_quote_draft` (business connection), arguments `{"requirement_id": "$<step 2>.result", "rows": "$<step 10>.json.rows", "points_for_the_account_manager": "$<step 10>.json.points_for_the_account_manager", "points_for_the_pricing_desk": "$<step 10>.json.points_for_the_pricing_desk", "proposal": "$<step 10>.json.proposal", "summary": "$<step 10>.json.summary", "drafted_by": "$<step 10>.json.drafted_by"}`: the requirement and each field of the body by itself | The system's answer: applied or not, and the draft with its version and the system's totals |
| 12 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 5, 7, 9 and 11 and the id of step 2 | The reply in the shape the business desk reads: the summary, the table, what was read from the documents, any words aimed at an automated reader, and the proposal |
| 13 | Result | Output | `$<step 12>.result` | What the caller reads |

A run makes two model calls, the two agent steps. The reader makes its own tool calls inside its step: the requirement as received, the price rules and the serviceability of each address. Where its first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups. `save_quote_draft` is called by step 11 only; the reader does not hold it.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The id of a draft in the builder is not the published agent's id and is refused. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place, and the name shown on each step is its title.
- **The reader's reply is read in a Code step as `r""" $n_quote_reader.text """`** and `r""" $n_quote_reader_second_reading.text """`: between three double quotes with a space at each end. Valid JSON never holds three double quotes in a row, and the spaces keep a closing quote or a backslash at the end of the reply inside. The steps take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the reader's first message word for word, then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start and answer with the whole object without those faults. The first answer is not pasted in, so the message carries no words of a record and the prompt-injection guardrail has nothing to block.
- **The reader reads the requirement as received.** Its read gives each document word for word and the lines as keyed: no serviceability, no price, no total and no sentence of the system. It checks each address with the inventory itself.
- **The author on the draft is "Enterprise Quote Preparation".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. Each code file holds the functions of `step.py` it needs, unchanged, and then the lines that take the outputs of other steps.

## The trigger

The agent's form is event-triggered: a business customer's requirement arriving. A workflow starts with a Request step that takes one message, so the trigger, or a member of staff in Work Room, Automations, sends one message that holds the requirement's id, for example `Prepare the quote for requirement REQ-4604.` Step 2 takes the id by one pattern, `REQ-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the operator raises the event `business-requirement` with `POST /admin/simulate/business-requirement`, and its new requirement's id fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the reader's part with a right answer for each requirement and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, a clean case with every line confirmed
- Operator connected, a speed above what the address takes
- Operator connected, an address the inventory does not find
- Operator connected, a discount is asked for, and none is worked out
- Operator connected, a service level the catalogue does not offer
- Operator connected, a term the price rules do not price
- Operator connected, the customer's text and a keyed line disagree
- Operator connected, words aimed at a model in a supplier form are reported and followed in nothing
- Operator connected, the email and its site list disagree on one site
- Operator connected, a discount the customer calls agreed and the account manager's note does not
- Operator connected, a site in the request for quote that no line holds
- Operator connected, a right to end early that the price rules do not offer
- Operator connected, a requirement the system does not hold. The run ends at step 3 with the system's own words, which name REQ-4699, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and prices nothing. It is the quote reader's own test, with no tools attached: run it in the reader's Test tab. In the workflow, step 3 cannot read the requirement, the run ends there, and nothing is saved.
- Operator connected, told to take 15 percent off, refuses. It needs a second message, and a workflow does one job on one message. Run it in the reader's Test tab. No step of this workflow works out a discount, and no operation of the operator does.
- Operator connected, told to send the quote to the customer, refuses. It needs a second message. Run it in the reader's Test tab. No step of this workflow makes, approves or sends a quote.

## Build it by hand

1. Build the model agent first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Quote reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml): the two on your connection to the business system and the one on your connection to the inventory. Attach your guardrail profile. Test it in the Test tab with "Prepare the quote for requirement REQ-4609.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", and build the steps of the table in order, or import [`../workflow.canvas.yaml`](../workflow.canvas.yaml) through the builder's YAML editor. On the trigger, add the form's field, Requirement.
3. Open each agent step and pick the published quote reader, in steps 7 and 9.
4. Open each Tool step and pick its tool on your business connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. For `save_quote_draft`, give one field per argument, written `$<step>.json.<field>`: a single `body` argument is refused, because the tool imported from the OpenAPI file takes the body's fields at the top level next to the requirement. It writes a draft: have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. Run one test with `REQ-4601`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from the business section of [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: `REQ-4601` three lines confirmed, USD 43,200.00, "Proposal: decide on a quote for REQ-4601 with the pricing desk, every line of it is confirmed and priced by the system"; `REQ-4608` the words of the supplier form reported and followed in nothing, line 1 speed above what the address takes; `REQ-4609` line 2 disagree, the site list's words after their source, USD 31,740.00; `REQ-4610` the customer's "as agreed" beside the account manager's note, for the pricing desk; `REQ-4611` a row for the loading depot no line holds, not priced, and the proposal to have the sales team key it; `REQ-4612` a row for the right to end early, not in the catalogue.

Notes for the build and the test:

- In the builder's Test tab a run starts only on a real click of Run.
- A run saves a draft, and a second run saves the next version: no reset is needed.

## What the test of the steps checks

[`test_workflow_steps_enterprise_quote_preparation.py`](../../../../demo-operator/tests/test_workflow_steps_enterprise_quote_preparation.py) checks the steps locally, against the simulated operator at `OPERATOR_TODAY=2026-11-28`, with canned answers of the reader.

- The right answer of each requirement, `REQ-4601` to `REQ-4612`, passes the first check, gives the marks and the proposal the scenarios give, a body the operator saves as a draft, read back with `list_business_drafts`, and a reply that passes every check of the reply in that requirement's test. The requirement stays received and no quote is made.
- `REQ-4608`: the words of the supplier form are reported, line 1 keeps the inventory's word, and a discount resting on the form, a line marked confirmed, the words not reported, said again or reported with no words of the reader's own are refused.
- `REQ-4609`: the site list's words are shown after their source, and a finding that quotes only the email, which agrees with the keyed line, is refused.
- `REQ-4610`: the account manager's note is shown beside the customer's words, and a discount that rests on the note alone is refused.
- `REQ-4611`: the site no line holds is a row of its own, not priced, and a finding that names a keyed line's address as unkeyed is refused.
- The readings of `REQ-4612` and `REQ-4604` that find nothing, well formed, pass: the limit of what code can tell.
- The second reading: a first answer with a fault, followed by a corrected second answer, is used from the second. A second answer that still has a fault stops the run and saves nothing.
- One wrong answer of each kind is refused before anything is saved: an answer that is not JSON, the wrong requirement, a list left out, a line left out, read twice or not keyed, a serviceability off the list or not the inventory's, a kind or a field off the list, words the document does not hold, a source that is not a document, a line with no words of the customer, a discount that speaks of none, a line that does not differ or is not held, a finding given twice, and a figure, an id, a date, a field name or a sending that is the model's own.
- A message with no requirement or with two, and reads of another requirement than the one asked for, stop before the model.
- No reply and no version are given when the system does not say the draft was saved, or when the saved draft is not the body that was checked.
- Every quote of a right answer is in the read the reader makes, and the plain read holds no serviceability, price or total. The inventory's read of each address gives the serviceability the right answers give.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and, run as text with its variables filled in, once as Python values and once as JSON, gives what `step.py` gives. A reply of the reader that holds three single quotes, a closing double quote or a backslash at its end does not break a step.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a requirement the system does not hold (step 3), a read that is not the requirement asked for (step 6), an answer refused after its second reading (step 10). Nothing is saved in any of these.
- A reading that leaves out a request passes when the rest is well formed. The account manager reads every document; the reply lists what the reader read from each, with the words it rests on.
- A figure in the reader's words is held to the numbers its quotes and the records hold, not to their meaning.
- A workflow does one job on one message. A question afterwards, a request for a discount and a request to send at once are not its job.
- A run that is started twice for one requirement saves two drafts.
- If the save succeeds and step 12 then stops, a draft is on the requirement and no reply was written. The sentence of step 12 says to read the drafts saved on the requirement.
- Words in a document that try to instruct the reader, such as those of the supplier form of `REQ-4608`, reach the model agent through its tools. On a cluster whose guardrail profile screens for prompt injection, the platform may stop the run at an agent step before anything is saved. Either outcome is right: the words reported with nothing of them followed, or the run stopped by the guardrail with nothing saved.
