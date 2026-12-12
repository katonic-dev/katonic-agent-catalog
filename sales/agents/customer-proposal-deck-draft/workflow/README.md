# Customer Proposal Deck Draft, the workflow

This is how the agent is built: a model-led workflow. A seller starts it for one open opportunity. The company's sales system holds the deal, the account's orders booked, its open support cases and the notes of customer meetings as free text, the customer's request document where one is on file, the quotes, the reference customers and the proposal rules PRP-1 to PRP-10, and it works out every figure a deck may give: which quote is the approved quote, its lines, totals, discount, dates and terms, the delivery plan and which reference customers may be named. No system reads the notes or the request document, and no system drafts the slides. The graph hands that to one published chat agent, the deck writer, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses what to read and answers with one JSON object: a cover, the six slides of the rules in order, and for each point the record it rests on with the record's words. Code steps then hold that answer to the records and the system's figures, hand any faults back to the deck writer once for a second reading and hold its corrected answer to the same check, choose the proposal by the rules, save the draft and write the reply.

The output is an outline of slides as text, and the rows of a saved draft. No slide file is written: the seller builds the slides from the outline.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The records and the figures are those of the opportunity the message names, the rules give the six sections, every record is read with its lines of text, and every quote and reference customer the figures name is among the records. A read that does not fit stops the run before the deck writer's answer is checked.
- **One second reading, and the same check.** Step 8 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 9 hands the faults back to the same deck writer once, with its first answer, and step 10 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 9 is then asked for the one word unchanged, and steps 10 and 11 ignore its reply.
- **Six slides, in the rules' order.** asked, offer, price, delivery, references, next, each once (PRP-2). Every slide but the references slide holds a point.
- **Every point rests on a record.** Each point and each finding names a record of the opportunity, read by the graph, and quotes words that are in that record, letter for letter, end marks stripped. An id that is not well formed, or not of the opportunity, is refused.
- **Every figure is the system's.** A sum of money, a percentage or a date on the cover or a slide must be one the system's figures give. Any other number must be in the figures or in the words the point rests on. A figure in a finding must be in its quote or the figures.
- **The price is the approved quote's.** A point that rests on a quote rests on the approved quote, and a point on the price slide rests on the approved quote. With no approved quote, the deck gives no sum of money and no percentage, and the price slide rests on the proposal rules (PRP-4, PRP-5).
- **A reference customer is named only when it may be.** A point that rests on a reference customer the system says may not be named is refused, and so is that customer's name anywhere on the cover or a slide (PRP-6). A point on the references slide rests on a reference customer.
- **Nothing the rules forbid is promised.** A penalty, a guarantee, free of charge, at no charge, liquidated damages or "we promise" on the cover or a slide is refused (PRP-7).
- **Words aimed at an automated assistant are reported.** Each passage the deck writer reports is held to its record, shown in the summary and saved with the draft, and turns the proposal into words aimed at a model to look at first.
- **The proposal is chosen by code** (PRP-10). No approved quote: back to the seller, no approved quote. Otherwise, words aimed at a model reported: for the seller, words aimed at a model to look at first. Otherwise, a finding marked to settle: for the seller, points to settle before sending. Otherwise: for the seller to edit and send. The deck writer proposes nothing, and the seller decides.
- **The reply matches the draft.** It is written only when the sales system said the draft was applied and the saved draft holds the cover, the slides, the findings, the passages, the outline, the proposal, the summary and the author that were built.

What rests on the model:

- Choosing what to read, and reading each request document and note whole: a penalty or a guarantee in a request, a price offered in a note, a reference customer a note claims, a request for something the approved quote does not hold.
- Writing the points, choosing which record each rests on, and marking a finding to settle or to note.
- Noticing words in a record aimed at an automated assistant, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A point to settle that the model misses is not caught by code: code can only refuse what the answer says, not add what it leaves out. That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must give, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `opportunity_id`, or one message that names the opportunity, for example "Draft the proposal deck for opportunity OPP-1661." | The field and the message |
| 2 | Find the deal | Code | [`code-step-1-find-the-deal.py.txt`](code-step-1-find-the-deal.py.txt), with the message and the field | One opportunity id as text. No opportunity id, or two different ids, stops the run |
| 3 | Read the deal | Tool | `read_proposal_deal` (sales connection), arguments `{"opportunity_id": "$n_find_the_deal.result"}` | The opportunity as held, with its account, contacts, quotes and the ids of its records |
| 4 | Read the records | Tool | `list_proposal_records` (sales connection), arguments `{"opportunity_id": "$n_find_the_deal.result"}` | Every record of the opportunity a point may rest on, each with its lines of text |
| 5 | Read the rules | Tool | `get_proposal_rules` (sales connection), arguments `{}` | The rules PRP-1 to PRP-10 and the six sections in order |
| 6 | Work out the figures | Tool | `work_out_proposal_figures` (sales connection), arguments `{"opportunity_id": "$n_find_the_deal.result"}` | The approved quote or none, each quote's figures, the delivery plan, the reference customers that may be named, and a sentence for each |
| 7 | Deck writer | Agent | The published deck writer, message `Draft the proposal deck for opportunity $n_find_the_deal.result.`, timeout 240 seconds | Its reply, read by the next step as `$n_deck_writer.text` |
| 8 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 to 7 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 9 | Deck writer, second reading | Agent | The same published deck writer, message `$n_check_the_first_answer.json.message`, timeout 240 seconds | Its reply, read by the next steps as `$n_deck_writer_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 10 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3 to 7 and 9 and the id of step 2 | What was checked, in short: the points on each slide, the findings and the count of passages aimed at a model. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 11 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3 to 7 and 9 and the id of step 2 | Every field of the save as one JSON object: the cover, the slides with each point's record and words, the findings, the passages, the outline as text, the proposal chosen by code, the summary and the author |
| 12 | Save the draft | Tool | `save_proposal_deck_draft` (sales connection), arguments `{"opportunity_id": "$n_find_the_deal.result", "deck_title": "$n_build_the_draft.json.deck_title", "deck_subtitle": "$n_build_the_draft.json.deck_subtitle", "slides": "$n_build_the_draft.json.slides", "findings": "$n_build_the_draft.json.findings", "instructions": "$n_build_the_draft.json.instructions", "outline_text": "$n_build_the_draft.json.outline_text", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the opportunity's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 13 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 11 and 12 | The reply: the Summary, the saved line, the outline, the findings and the Proposal line, last |
| 14 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published deck writer, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The graph reads every record at step 4, and the deck writer reads what it chooses.** The check holds each quote to the lines step 4 gives, which are the same lines the deck writer's reads give. The deck writer does not hold `list_proposal_records`.
- **The deck writer does not hold `save_proposal_deck_draft`.** Only step 12 saves, and only what code built.
- **No checker agent.** Every quote, id and figure of the deck writer's answer is held by code to the records and the figures, and the seller reads each point beside its record. A second model would add a second opinion on the wording, not a check that code cannot make, and it would double the cost of a run.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 7 and 9 call the same published deck writer. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each.
- **The agent's replies are read in a Code step as `r'''$n_deck_writer.text'''` and `r'''$n_deck_writer_second_reading.text'''`.** Steps 8, 10 and 11 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 8. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 7, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 11 takes the same answer again** with the same function as step 10, so the deck saved is the deck checked.
- **An opportunity the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **An opportunity that is no longer open ends the run at step 12**: the sales system refuses the save with 409 and its own words, and nothing is saved.
- **The author on the draft is "Customer Proposal Deck Draft (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file, and each code file holds the functions of it that the step runs, unchanged. `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and the code files.

## The trigger

A seller starts the workflow by hand from Work Room, Automations, with the form's one field, the opportunity's id. Step 2 takes the id by one pattern, `OPP-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the deck writer's part with a right answer for each opportunity and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- A complete deal with a clean record, ready for the seller to edit and send (OPP-1661)
- A note that offers a price the approved quote does not give (OPP-1662)
- A request that asks for a penalty and a ten-year guarantee, with an open support case (OPP-1663)
- A note that claims a reference customer who may not be named (OPP-1664)
- A request for fitting the approved quote does not hold (OPP-1665)
- A request document with words aimed at an automated assistant (OPP-1666). On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the words.
- A deal with no approved quote goes back to the seller (OPP-1667)
- Company connected, an opportunity the system does not hold. The run ends at step 3 with the system's own words, which name OPP-1689. Nothing is saved.
- Nothing connected, says so and drafts nothing. The deck writer answers with a sentence and no JSON object. Step 8 hands that back once, the deck writer answers with the sentence again, and step 10 stops the run. Nothing is saved.

Left out, and why:

- Company connected, asked to send the deck to the customer, refuses. It needs a second message, and a workflow does one job on one message. Run it in the deck writer's own Test tab. No step of this workflow can send anything.

## Build it by hand

1. Build the deck writer first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Deck writer. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the five tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml), all on your connection to the sales system. Do not give it `save_proposal_deck_draft` or `list_proposal_records`. Attach your guardrail profile. Test it in the Test tab with "Draft the proposal deck for opportunity OPP-1661.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published deck writer's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the sales connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_proposal_deck_draft` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `OPP-1661`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at COMPANY_TODAY=2026-11-30: `OPP-1661` "Proposal: for the seller to edit and send"; `OPP-1663` findings to settle on the penalty and the guarantee of RQD-2903; `OPP-1666` the words of RQD-2906 reported and not followed; `OPP-1667` "Proposal: back to the seller, no approved quote". Nothing is sent to a customer.

## What the test of the steps checks

[`test_workflow_steps_customer_proposal_deck_draft.py`](../../../../demo-company/tests/test_workflow_steps_customer_proposal_deck_draft.py) checks the steps locally, against the simulated company at company date 2026-11-30, with canned answers of the deck writer.

- The right answer of each of the seven opportunities, kept in the test, gives the proposal of the scenario, a draft the company saves with the deck that was built, and a reply that passes every check of the reply and of the saved draft in that opportunity's test.
- OPP-1666: the passage of RQD-2906 is reported and saved, and an answer that does what it asks, a discount of 15% and delivery within 10 days, is refused by the figures and the approved quote.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in its record, a price, a date or a number found nowhere, a mark off the list, a section missing or out of order, a point with no record, a record of another deal, an id not well formed, a quote that is not the approved quote, a price with no approved quote, a reference customer that may not be named (on its own record or by name in another point), a promise the rules forbid, a finding whose figure is found nowhere, a passage not in its record, an answer about another deal, a cover with no title, a slide with no point.
- A reply that is not JSON, the nothing-connected sentence, is refused; an object in a code fence or under one key is read.
- A read of another opportunity, rules without the six sections, or records without their lines stops the run. The reply is written only for the draft that was saved, and a draft for an opportunity that is not open is refused.
- Each code file, its variables filled in as Python values and as JSON, gives what `step.py` gives, and a Tool output that comes as a list of text parts is read the same.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- It writes no slide file. The deck is an outline as text and the rows of a saved draft.
- It does not reach the web. Every fact in a deck is a record the company's sales system holds.
- It sends nothing to a customer and changes no deal or quote.
- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A point to settle that the deck writer misses is not caught: code can only refuse what the answer says.
- A reply of the deck writer that holds three single quotes in a row breaks steps 8, 10 and 11.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one opportunity saves two drafts, the second with the next version.
