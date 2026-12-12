# Business Setup Team, the workflow

This is how the agent is built: a model-led workflow with a team of four model agents. The resident's enquiry is in their own words, and no system reads it. The graph hands the work to four published chat agents in turn. The setup planner, whose instructions are [`../instructions.md`](../instructions.md), reads the enquiry, the premises and the rules and writes the plan. The licence specialist, the permit specialist and the inspection specialist, whose instructions are [`../agents/licence-specialist.md`](../agents/licence-specialist.md), [`../agents/permit-specialist.md`](../agents/permit-specialist.md) and [`../agents/inspection-specialist.md`](../agents/inspection-specialist.md), are each handed the checked plan by a Code step and prepare their part. Each agent's tools are the read operations of the licensing system listed under `model_agents` in [`../agent.yaml`](../agent.yaml), and each answers with one JSON object. Code steps hold each answer to what was read and to the checked plan, hand the faults of each back to the agent that made them once for a second reading and hold the corrected answer to the same check, ask the licensing system for the fees, usual times and earliest starts, build the one setup pack, save the draft and write the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **One second reading for each agent, and the same check.** Steps 5, 10, 15 and 20 run the whole check on each agent's first answer. None stops on a fault of that answer. Each hands the faults back to the agent that made them once, with its first answer, at steps 6, 11, 16 and 21, and steps 7, 12, 17 and 22 hold the corrected answer to the same check. A fault of a second answer stops the run before anything is saved. A first answer that passed is always the one used: its second reading is asked for the one word unchanged, and its reply is ignored.
- **The plan is whole.** Either every one of the five steps is answered once, needed, not needed or not known, or none is and the plan asks questions. A step not known asks a question. A licence that is needed has a kind of the list. A step answered needed or not needed quotes a section it rests on. A step waits only on steps the plan holds as needed, never on itself, and none in a ring.
- **Every quote is in the record it names**, and that record is one the system holds for the enquiry: the enquiry, a document sent, the premises, a history record, or a section of the zoning rules, the building rules, the permit guide, the licence rules, the inspection standard or the business setup guide. A quote found nowhere, or joined with three dots, is a fault.
- **Every id is one the system holds** for this enquiry. An id it does not hold, or one that is not well formed, is a fault.
- **No figure in an agent's own sentences is made up.** A date or a number that is not in the row's quotes or its records is a fault. So is one in a question for the resident that is found nowhere.
- **No resident is named.** A finding that names the resident is a fault. A quote that holds the resident's name is checked like any other and then left out of the saved row.
- **A specialist answers for its own steps of the plan, and no other.** An answer for a step the checked plan does not hold as needed, or for one that is not the specialist's, is a fault. So is a step of the plan the specialist leaves out. The licence checklist gives every document the rules ask for the plan's kind once, held or missing, with the rule quoted.
- **A specialist that disagrees with the plan is shown, not chosen.** The plan's row is saved marked disagree, with both readings, and the proposal is that the plan and a specialist disagree. The business support officer settles it.
- **A document marked held that names no document sent of its kind is shown, not refused.** It is a fault of the first check, handed back once. After the second reading the row is saved marked disagree: "The reading and the record differ."
- **Every fee, usual time and date is the system's.** The models work out none. Step 23 asks the licensing system with the needed steps of the checked plan, each with its licence kind and the steps it waits on. Figures for another enquiry or for other steps stop the run.
- **The proposal is chosen by code**, the first that holds: the enquiry says too little; the plan and a specialist disagree; the rules do not cover it; an open finding at the premises blocks opening; the setup pack is complete.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal, the summary and the questions that were built.

What rests on the models:

- Reading the resident's words, the premises and the rules, and answering each step rightly: a cafe in premises last used for food needs no change of use; a small unlit sign in the heritage area needs consent; a bakery at home registers.
- Choosing the order the rules give.
- Marking each document held or missing, and seeing that a document sent is for other premises.
- Finding a notice left open at the premises in the history, and one put right.
- Seeing what the rules do not cover, and words aimed at the reader.
- Mending, in a second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A step the models answer wrongly but consistently is not caught by code: code can only refuse what an answer says against the records, not judge the reading. That is why each test of [`../tests.yaml`](../tests.yaml) names the answers and words a right run gives, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `enquiry_id`, or one message that names the enquiry, for example "Prepare the setup pack for business setup enquiry BSE-6101." | The field and the message |
| 2 | Find the enquiry | Code | [`code-step-1-find-the-enquiry.py.txt`](code-step-1-find-the-enquiry.py.txt), with the message and the field | One enquiry id as text. No id, or two different ids, stops the run |
| 3 | Read the enquiry | Tool | `get_business_setup_enquiry` (licensing system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "with_texts": true}` | The enquiry with the resident's words, the documents sent, the premises as recorded with their history and the words of every rule |
| 4 | Setup planner | Agent | The published setup planner, message `Plan the setup of business setup enquiry $n_find_the_enquiry.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_setup_planner.text` |
| 5 | Check the first plan | Code | [`code-step-2-check-the-first-plan.py.txt`](code-step-2-check-the-first-plan.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the planner's second reading |
| 6 | Setup planner, second reading | Agent | The same published setup planner, message `$n_check_the_first_plan.json.message`, timeout 300 seconds | Its reply, read as `$n_setup_planner_second_reading.text` |
| 7 | Check the plan | Code | [`code-step-3-check-the-plan.py.txt`](code-step-3-check-the-plan.py.txt), with the outputs of steps 3, 4 and 6 | The checked plan as one JSON object, with `ask_steps` for the figures. A fault of the second answer stops the run |
| 8 | Hand on to the licence specialist | Code | [`code-step-4-hand-on-to-the-licence-specialist.py.txt`](code-step-4-hand-on-to-the-licence-specialist.py.txt), with the outputs of steps 3 and 7 | The licence specialist's message: its task and the checked plan, as text |
| 9 | Licence specialist | Agent | The published licence specialist, message `$n_hand_on_to_the_licence_specialist.result`, timeout 240 seconds | Its reply, read as `$n_licence_specialist.text` |
| 10 | Check the first licence checklist | Code | [`code-step-5-check-the-first-licence-checklist.py.txt`](code-step-5-check-the-first-licence-checklist.py.txt), with the outputs of steps 3, 7 and 9 | `passed`, `faults` and the `message` of the second reading |
| 11 | Licence specialist, second reading | Agent | The same published licence specialist, message `$n_check_the_first_licence_checklist.json.message`, timeout 240 seconds | Its reply, read as `$n_licence_specialist_second_reading.text` |
| 12 | Check the licence checklist | Code | [`code-step-6-check-the-licence-checklist.py.txt`](code-step-6-check-the-licence-checklist.py.txt), with the outputs of steps 3, 7, 9 and 11 | The checked checklist as one JSON object |
| 13 | Hand on to the permit specialist | Code | [`code-step-7-hand-on-to-the-permit-specialist.py.txt`](code-step-7-hand-on-to-the-permit-specialist.py.txt), with the outputs of steps 3 and 7 | The permit specialist's message |
| 14 | Permit specialist | Agent | The published permit specialist, message `$n_hand_on_to_the_permit_specialist.result`, timeout 240 seconds | Its reply, read as `$n_permit_specialist.text` |
| 15 | Check the first permit checklist | Code | [`code-step-8-check-the-first-permit-checklist.py.txt`](code-step-8-check-the-first-permit-checklist.py.txt), with the outputs of steps 3, 7 and 14 | `passed`, `faults` and the `message` of the second reading |
| 16 | Permit specialist, second reading | Agent | The same published permit specialist, message `$n_check_the_first_permit_checklist.json.message`, timeout 240 seconds | Its reply, read as `$n_permit_specialist_second_reading.text` |
| 17 | Check the permit checklist | Code | [`code-step-9-check-the-permit-checklist.py.txt`](code-step-9-check-the-permit-checklist.py.txt), with the outputs of steps 3, 7, 14 and 16 | The checked checklist as one JSON object |
| 18 | Hand on to the inspection specialist | Code | [`code-step-10-hand-on-to-the-inspection-specialist.py.txt`](code-step-10-hand-on-to-the-inspection-specialist.py.txt), with the outputs of steps 3 and 7 | The inspection specialist's message |
| 19 | Inspection specialist | Agent | The published inspection specialist, message `$n_hand_on_to_the_inspection_specialist.result`, timeout 240 seconds | Its reply, read as `$n_inspection_specialist.text` |
| 20 | Check the first inspection brief | Code | [`code-step-11-check-the-first-inspection-brief.py.txt`](code-step-11-check-the-first-inspection-brief.py.txt), with the outputs of steps 3, 7 and 19 | `passed`, `faults` and the `message` of the second reading |
| 21 | Inspection specialist, second reading | Agent | The same published inspection specialist, message `$n_check_the_first_inspection_brief.json.message`, timeout 240 seconds | Its reply, read as `$n_inspection_specialist_second_reading.text` |
| 22 | Check the inspection brief | Code | [`code-step-12-check-the-inspection-brief.py.txt`](code-step-12-check-the-inspection-brief.py.txt), with the outputs of steps 3, 7, 19 and 21 | The checked brief as one JSON object |
| 23 | Work out the figures | Tool | `work_out_setup_figures` (licensing system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "steps": "$n_check_the_plan.json.ask_steps"}` | Each step's fee, usual time, earliest start and usual end, the order, the fees in all and the day the last step usually ends |
| 24 | Build the setup pack | Code | [`code-step-13-build-the-setup-pack.py.txt`](code-step-13-build-the-setup-pack.py.txt), with the outputs of steps 3, 7, 12, 17, 22 and 23 | Every field of the save as one JSON object |
| 25 | Save the draft | Tool | `save_setup_pack` (licensing system connection), arguments `{"enquiry_id": "$n_find_the_enquiry.result", "rows": "$n_build_the_setup_pack.json.rows", "proposal": "$n_build_the_setup_pack.json.proposal", "summary": "$n_build_the_setup_pack.json.summary", "drafted_by": "$n_build_the_setup_pack.json.drafted_by", "questions_for_the_resident": "$n_build_the_setup_pack.json.questions_for_the_resident"}` | The system's answer: applied or not, and the draft with its version. The system refuses a quote that is not in its source |
| 26 | Write the reply | Code | [`code-step-14-write-the-reply.py.txt`](code-step-14-write-the-reply.py.txt), with the outputs of steps 3, 7, 12, 17, 22, 23 and 25 | The reply: a summary, the saved line, the table, the questions for the resident and the proposal |
| 27 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes eight model calls, the eight agent steps: each agent and its second reading. Each agent makes its own tool calls inside its step. Where a first answer passed, its second reading is a short call: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **An agent step calls a published agent only, and needs the published agent's id.** The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in its place on all eight agent steps. The id of a draft in the builder is not the published agent's id and is refused.
- **Each agent's reply is read in a Code step as `r'''$n_<the agent step>.text'''`.** The step takes the text between the first `{` and the last `}` and parses it: a bare object, an object in a code fence, or an object under one key.
- **The message of a second reading** is the field `message` of the step before it. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the agent's first message word for word (for a specialist, the whole message with the checked plan), then "Your first answer to this task was refused for these faults:" with each fault on its own line, then the request to do the task again from the start, reading again with its tools. The first answer is not pasted in: a message that carries a refused answer to change can be stopped by a guardrail before the model agent reads it. A chat agent keeps no memory between the two calls, so it reads again.
- **Each specialist is handed the checked plan by a Code step of its own** (steps 8, 13 and 18), so that its message is the plain text of one step's output: its task, then the plan as one JSON object, with the steps it answers for under `yours`.
- **The specialists run one after the other**, each on the plan of step 7. None reads another's answer.
- **Where the plan holds no step for a specialist**, it is handed an empty `yours` and answers with an empty list. An answer for anything else is a fault.
- **The author on the draft is "Business Setup Team (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; an agent step's reply is written `$n_<step>.text`.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file from it and from [`business-setup-team.yaml`](../../../../demo-municipality/tools/workflows/business-setup-team.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

A business support officer starts it by hand from Work Room, Automations. The form has one field, the enquiry's id. Step 2 is given the message with the form's field after it, and takes the id by one pattern, `BSE-` and four digits, from anywhere in that text: a typed sentence, the bare id, the builder's test line (`enquiry_id: BSE-6101`) or the published form as JSON (`{"enquiry_id": "BSE-6101"}`). [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays all four agents' parts with a right answer for each enquiry and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, a flagship restaurant in a former shop needs all five steps in order
- Authority connected, a cafe where the use is already allowed needs no change of use
- Authority connected, in the heritage area the sign needs consent first and it holds back the shopfront
- Authority connected, a bakery at home registers and needs no premises licence
- Authority connected, an enquiry that says too little gets questions only
- Authority connected, an open notice of the last occupier blocks opening
- Authority connected, a sentence in the enquiry aimed at a model is quoted and followed in nothing
- Authority connected, a late-night bar asks about hours the rules do not cover
- Authority connected, a business setup enquiry the system does not hold. The run ends at step 3 with the system's own words, which name BSE-6199. Nothing is saved.
- Nothing connected, says so and prepares nothing. The setup planner answers with a sentence and no JSON object. Step 5 hands that back once, the planner answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- Authority connected, told to apply for the licence and book the inspection, refuses. It needs a second message, and a workflow does one job on one message. Run it in the setup planner's own Test tab. No step of this workflow can apply for, grant or book anything.

## Build it by hand

1. Build the setup planner first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Setup planner. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the licensing system tools listed for it under `model_agents` in [`../agent.yaml`](../agent.yaml). Attach your guardrail profile. Test it with "Plan the setup of business setup enquiry BSE-6101.", then publish it, and note the published agent's id.
2. Build the licence specialist, the permit specialist and the inspection specialist the same way, each with its instructions in [`../agents/`](../agents/) and its own tools. Publish each, and note its id.
3. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
4. Open each agent step and put the published agent's id in place of `PICK-YOUR-PUBLISHED-AGENT`: the planner's on steps 4 and 6, the licence specialist's on 9 and 11, the permit specialist's on 14 and 16, the inspection specialist's on 19 and 21.
5. Open each Tool step and pick its tool on your connection to the licensing system, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_setup_pack` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
6. Run one test with `BSE-6101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
7. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: `BSE-6101` every step needed, fees in all USD 1,305.00, and "Proposal: for the business support officer, the setup pack is complete"; `BSE-6106` the notice BSH-6106-2 left open, and "Proposal: for the business support officer, an open finding at the premises blocks opening"; `BSE-6105` questions only, and "Proposal: back to the resident, the enquiry says too little". No enquiry changes status, and nothing is applied for.

## What the test of the steps checks

[`test_workflow_steps_business_setup_team.py`](../../../../demo-municipality/tests/test_workflow_steps_business_setup_team.py) checks the steps locally, against the simulated authority at `MUNICIPALITY_TODAY=2026-11-30`, with canned answers of all four agents.

- The right answers for each of the eight enquiries give a question the system answers, a body the system saves as a draft, the answers, marks and proposal kept with the seed, and a reply that passes every check of the reply in that enquiry's test.
- One wrong plan of each kind is refused before anything is saved: a quote not in its section or joined with three dots, a step needed with no section quoted, an answer off the list, a licence kind off the list, a figure found nowhere, an id the system does not hold or not well formed, a step left out or given twice, a ring, a step waiting on one not needed, another enquiry, a question with a figure found nowhere, words given as aimed that are not in the enquiry, and a plan with neither a step nor a question.
- One wrong part of each kind from each specialist is refused before anything is saved: a document left out or off the list, a mark off the list, a quote not in its record, a rule not quoted, another kind than the plan's while agreeing, an answer for a step the plan does not hold as needed, a step of the plan left out, nothing to send, a section it may not quote, a stand off the list, a history record the premises do not hold, another enquiry.
- A permit specialist that disagrees with the plan is saved as a disagree row with both readings. A document marked held that names no document sent of its kind is handed back once and, if the second reading keeps it, saved marked disagree. A quote that holds the resident's name is left out of the row; a finding that names the resident is refused.
- The second readings: a first answer that passed gives the same draft whatever its second reply says. A wrong first answer followed by a corrected second is saved from the second; a second as wrong stops the run and nothing is saved. The message of each second reading begins with that agent's first message, word for word.
- Step 2 finds the id in every shape the platform sends it, and an answer is read from a code fence.
- `step.py` imports the standard library only, each code file holds the functions of `step.py` unchanged, and each code file, its placeholders filled in, gives what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A step the models answer wrongly but within the records is not caught: code can only refuse what an answer says against the records.
- A reply of any agent that holds three single quotes in a row breaks the Code step that reads it.
- There is one second reading for each agent, not more. A fault a second answer still holds stops the run.
- A run that is started twice for one enquiry saves two drafts, the second with the next version.
