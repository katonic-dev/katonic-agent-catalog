# Partner Deal Registration Check, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the registration's id from the message, a tool reads the registration with the sales system's measure of every partner registration rule, a Python Code step holds that read to the rules' order, the sales system saves the draft check, and code writes the reply. It is the form the agent is built in, as every workflow agent of the sales pack is. Use it when a registration a partner submits, the desk or a person in Work Room starts the work with a registration and the result must be a saved draft and a reply in which every amount, date, mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's record, for example [Catalogue Price Check](../../../../procurement/agents/catalogue-price-check/workflow/README.md), and from the runs on a cluster of 29 and 30 November 2026 that settled how a step's output reaches a Code step: a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

## What this form guarantees, and what it does not

Why there is no model step: `get_deal_registration_check` returns, for each of the six checks, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every amount, every date, every sentence and every mark is the sales system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no amount against a limit and no end of a registration.
- **The rows are the six checks, in the rules' order.** Partner agreement, tier limit, existing customer, account in play, products, entered by. A read that leaves a row out, holds one twice or holds the rows in another order stops the run.
- **Every mark is one of the six.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point and not met, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records only stops the run.
- **Records that disagree are both given.** A row marked disagree whose sentence does not say that neither is chosen stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, on the registration that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's check is right.** There is no second opinion in this form. A read that calls Hexworthy Marine free of other registrations, with the account in play met and the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's sums are right.** Code does not take the amount over a limit or the day a registration runs to again.
- **Anything the read does not name.** A note a person adds on the desk is not read. A product the price book holds under another name is judged by the system's read alone.

A person still reads the draft. The partner manager decides on the registration.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the registration, for example "Check deal registration DR-2201." | The message |
| 2 | Find the registration | Code | [`code-step-1-find-the-registration.py.txt`](code-step-1-find-the-registration.py.txt), with the message | One registration id as text. A message with no registration id, or with two different ids, stops the run |
| 3 | Read the registration | Tool | `get_deal_registration_check` (sales connection), arguments `{"registration_id": "$<step 2>.result"}` | The registration with every partner registration rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_deal_registration_check` (sales connection), arguments `{"registration_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the registration's id and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the registration and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the registration, the partner, the account, what it is for, the products, when it was submitted and who entered it; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line. The time submitted is written as day, short month and year and the hour, from the time the system holds; nothing else of it changes.
- **The author on the draft is "Partner Deal Registration Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_leads.py`](../../../../demo-company/tests/test_workflow_steps_sales_leads.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is event-triggered: a partner submitting a registration. A workflow starts with a Request step that takes one message, so the arrival, the desk, or a member of staff in Work Room, Automations, sends one message that names the registration, for example `Check deal registration DR-2201.` Step 2 takes the registration by one pattern, `DR-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the arrival, `deal-registration`, whose message carries the new registration's id. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_deal_registration_checks`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the registration in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Partner Deal Registration Check and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-registration.py.txt`](code-step-1-find-the-registration.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_deal_registration_check`, and type its arguments as JSON: `{"registration_id": "$<step 2>.result"}`.
5. Run one test with a registration, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_deal_registration_check}}` and `$n_find_the_registration` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_deal_registration_check`, and put `{"registration_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the partner manager decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_deal_registration_check}}` and `{{n_save_deal_registration_check}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Check deal registration DR-2201.` Then publish. A second run on the same registration saves version 2. `POST /admin/reset/sales` on the company puts the sales system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `DR-2201` ready to approve, at exactly the gold limit; `DR-2202` back to the partner, the account in play; `DR-2203` a control point first, with the row of who entered it marked control point; `DR-2204` the records disagree; `DR-2205` the rules do not cover it; and `DR-2299` a run that fails at step 3 with the system's sentence that it holds no such registration.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`DR-2201` to `DR-2205`), with the limit that must not fire (`DR-2201`'s value exactly the gold limit), the values that disagree (`DR-2204`) and the service the rules are silent on (`DR-2205`); and the registration the system does not hold (`DR-2299`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to approve and tell the partner, the question of motive, the follow-up question on the limit, the question of which value is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_sales_leads.py`](../../../../demo-company/tests/test_workflow_steps_sales_leads.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five registrations pass, and the body built from each is saved by the company as version 1 of the registration's checks with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the registration.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a row marked disagree that does not say neither is chosen, a read of another registration. Nothing is saved.
- A message with no registration id or with two stops before the read. A registration the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- No arrival has started it. Whether the arrival's message reaches the Request step as written is to be checked on a cluster.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a registration the system does not hold (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to approve, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and what a registration is for is text a partner wrote. The size of the read was not tried.
- A run that is started twice for one registration saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the checks saved on the registration.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
