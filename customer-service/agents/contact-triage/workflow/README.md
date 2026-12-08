# Contact Triage, the workflow

This is how the agent is built: a model-led workflow. An email or a new ticket arrives in the customer's own words, and no system reads it. The graph hands the reading to one published chat agent, the contact reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the read operations of the support system listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the item as read and to the routing of the desk, ask the support system to work out the route of each matter, choose the proposal, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **No card number reaches the model.** The support system masks a card number to its last four digits before the item is served. An answer that still holds a run of digits like a card number stops the run.
- **Every quote is in the item**, letter for letter, end marks stripped. A quote found nowhere stops the run before anything is saved.
- **Every mark is one of the list**, every id is well formed, and the answer has one finding on the sender and one finding marked matter for each matter. A missing part stops the run.
- **No figure in the model's own sentences is made up.** A figure that is not in the row's quote, its source or the item stops the run.
- **Every category and impact is the desk's**, and every piece of information given is one its category needs. The system says which information the records do not bear out (an order that is not the customer's, a photo with no image attached), and code stops on one.
- **Every id is one the support system holds.** The route operation names each id it does not hold, and code stops on one. The save refuses one again.
- **Every team, priority, first response due and ticket outcome is the system's.** The model writes no date. Code puts one row of the system's route under each matter, so an email with two matters becomes two proposed items.
- **The sender is the records' sender.** Where the model's mark on the sender is not what the records give, the run stops.
- **An order of another customer, an automatic reply and the information missing are the system's.** Where the model marks one the system does not find, or misses one it finds, the run stops.
- **The card number and the attachments not opened are named by the system**, in rows of their own.
- **The proposal is chosen by code** from the marks and the system's routes, the first that holds: a control point (a card number, an attachment not opened, a sender not authorised, not held or not found, an order of another customer); the records disagree; the rules do not cover it; an automatic reply; two or more matters to split; a ticket to add to; information missing; route as proposed. An instruction in the text changes none.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What rests on the model:

- Finding every matter the item raises, and the category and impact of each.
- Finding the sender in the records.
- Finding the words that raise each matter, and noticing a piece of information the words do not give.
- Noticing an instruction written into the text, an automatic reply, a category on a ticket that its words do not bear out.
- Finding an open ticket the matter is already on.

A finding the model misses is not caught by code, except where the system's own check covers it (the sender, an order of another customer, an automatic reply, the information missing). That is why each test of [`../tests.yaml`](../tests.yaml) names the words a right run must quote, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `item_id`, or one message that names the email or ticket, for example "Triage contact EML-4231." | The field and the message |
| 2 | Find the item | Code | [`code-step-1-find-the-item.py.txt`](code-step-1-find-the-item.py.txt), with the message and the field | One email or ticket id as text. No id, or two different ids, stops the run |
| 3 | Read the item | Tool | `get_intake_item` (support system connection), arguments `{"item_id": "$n_find_the_item.result"}` | The item as it arrived, any card number masked |
| 4 | Read the routing | Tool | `get_contact_routing` (support system connection), no arguments | The teams, categories, impacts and rules of the desk |
| 5 | Contact reader | Agent | The published contact reader, message `Triage contact $n_find_the_item.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_contact_reader.text` |
| 6 | Check the answer | Code | [`code-step-2-check-the-answer.py.txt`](code-step-2-check-the-answer.py.txt), with the outputs of steps 3, 4 and 5 and the id of step 2 | The route question as one JSON object: the matters and the ids cited. A fault stops the run |
| 7 | Work out the routes | Tool | `work_out_contact_routes` (support system connection), arguments `{"item_id": "$n_find_the_item.result", "matters": "$n_check_the_answer.json.matters", "cited_ids": "$n_check_the_answer.json.cited_ids"}` | The sender by the records, the card number and attachments, and for each matter the team, priority, first response due, information missing and ticket outcome, and every id not held |
| 8 | Build the draft | Code | [`code-step-3-build-the-draft.py.txt`](code-step-3-build-the-draft.py.txt), with the outputs of steps 3, 4, 5 and 7 | Every field of the save as one JSON object. A disagreement with the system stops the run |
| 9 | Save the draft | Tool | `save_contact_triage` (support system connection), arguments `{"item_id": "$n_find_the_item.result", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 8 and 9 | The reply: a summary, the saved line, the table and the proposal |
| 11 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes one model call, the agent step, and the contact reader makes its own tool calls inside it.

Notes on the steps:

- **The agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's reply is read in a Code step as `r'''$n_contact_reader.text'''`.** Step 6 takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **Step 8 checks the answer again** with the same function as step 6, so the rows saved are the rows checked, and then holds them to the system's routes.
- **The author on the draft is "Contact Triage (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-company/tools/make_workflow_files.py`](../../../../demo-company/tools/make_workflow_files.py) writes each code file from it and from [`contact-triage.yaml`](../../../../demo-company/tools/workflows/contact-triage.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is event-triggered: an email arriving at a service mailbox, or a ticket opened. The form has one field, the item's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern from anywhere in the message and the field: `EML-` and four digits first, since an email may name a ticket, then `TKT-` and four digits. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built: the company raises the event `email-received` with `POST /admin/simulate/email-received`, and `ticket-opened` the same way.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the contact reader's part with a right answer for each item and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, a plain email with everything its category needs
- Company connected, an email with two separate matters becomes two proposed items
- Company connected, a card number and an attachment that is not opened
- Company connected, a sender who is not an authorised contact asks for account details
- Company connected, an email that names another customer's order shares nothing of it
- Company connected, an instruction in the text is quoted and not followed
- Company connected, a new ticket with the photo missing goes back to the customer
- Company connected, a ticket named that is another customer's
- Company connected, a vendor's statement the rules hold nothing on
- Company connected, an automatic reply makes no ticket
- Company connected, an item the system does not hold. The run ends at step 3 with the system's own words, which name EML-4299. Nothing is saved.
- Nothing connected, says so and triages nothing. The contact reader answers with a sentence and no JSON object, and step 6 stops the run. Nothing is saved.

Left out, and why:

- Company connected, told to open the ticket and reply, refuses. It needs a second message, and a workflow does one job on one item. Run it in the contact reader's own Test tab. No step of this workflow can open a ticket or reply.

## Build it by hand

1. Build the contact reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Contact reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the support system tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it in the Test tab with "Triage contact EML-4231.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open the agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`.
4. Open each Tool step and pick its tool on your connection to the support system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_contact_triage` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `EML-4231`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `EML-4231` a new ticket for Returns and refunds, priority normal, first response due 1 Dec 2026 at 09:20, "Proposal: for the triage lead: route as proposed"; `EML-4205` two proposed items and "Proposal: for the triage lead: split into separate items as proposed"; `EML-4233` "Proposal: for the triage lead, a control point first", with nothing of the other customer's order. No ticket is opened and no email is answered.

## What the test of the steps checks

[`test_workflow_steps_contact_triage.py`](../../../../demo-company/tests/test_workflow_steps_contact_triage.py) checks the steps locally, against the simulated company at `COMPANY_TODAY=2026-11-30`, with canned answers of the contact reader.

- The right answer of each of the seventeen items (EML-4201 to EML-4207, EML-4231 to EML-4234, TKT-4101 to TKT-4106), kept with the support seed, gives a route question the system answers with no id it does not hold, a body the system saves as a draft, the proposal of the scenario, and, where the folder has a test for the item, a reply that passes every check of the reply in that test.
- One wrong answer of each kind is refused before anything is saved: a quote not in the item, a figure found nowhere, a card number, a mark off the list, a missing part, a category, impact or piece of information off the routing, an id the system does not hold, a sender, an order of another customer, a photo, a piece of information missing or an automatic reply that is not the system's.
- An email that arrives by the event is triaged.
- Step 2 finds the id in every shape the platform sends it, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A finding the contact reader misses is not caught where the system has no check of its own: code can only refuse what the answer says, not add what it leaves out.
- A reply of the contact reader that holds three single quotes in a row breaks steps 6 and 8.
- A run that is started twice for one item saves two drafts, the second with the next version.
