# NDA Review, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the NDA's id from the message, a tool reads the NDA with the legal system's measure of every playbook rule, a Python Code step holds that read to the rules' order, the legal system saves the draft review, and code writes the reply. It is the form the agent is built in, as every workflow agent of the legal pack is. Use it when an NDA that arrives, the desk or a person in Work Room starts the work with an NDA and the result must be a saved draft and a reply in which every clause, figure, mark, reply point and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's record, for example [Catalogue Price Check](../../../../procurement/agents/catalogue-price-check/workflow/README.md), and from the runs on a cluster of 29 and 30 November 2026 that settled how a step's output reaches a Code step: a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

Nothing this form writes is legal advice, and nothing in it is final. Commercial counsel decides each position, and the general counsel each position beyond the playbook's fallback.

## What this form guarantees, and what it does not

Why there is no model step: `get_nda_review` returns, for each row of the review, the item, the rule, the standing in the words of the marks and the system's sentence, then the reply points with the playbook's standard wording and the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the review out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every figure, every sentence and every mark is the legal system's.** Each row is the system's item, sentence, rule and standing, copied. Code works out no period, no count of days and no position.
- **The rows are in the rules' order.** The required terms present; each missing term; each position whose term is not missing (period, governing law, non-solicitation, return or destruction, residuals and damages); the clauses outside the playbook, one row or a row for each clause; the open matters check. A read that leaves a row out, holds one twice, holds the rows in another order, or keeps the row of a position whose term it calls missing, stops the run.
- **Every mark is one of the nine, and one its row can carry.** The required terms present are present, a missing term is missing, a position is standard, fallback, beyond the fallback or disagree, a clause outside the playbook is rules silent, the open matters check is nothing found or control point. Anything else stops the run.
- **The reply points belong to the rows.** Where a row is marked fallback or beyond the fallback, the system must give reply points, and each reply point must be for a clause such a row names. Otherwise the run stops.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, missing, beyond the fallback and fallback, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the record and no motive stops the run.
- **Records that disagree are both given.** A row marked disagree whose sentence does not say that neither is chosen stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, on the NDA that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's review is right.** There is no second opinion in this form. A read that calls Ostley Hydraulics' five years, law of Ostrenia and twelve months standard, drops the reply points and changes the proposal to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's sums are right.** Code does not take a period or a count of days again.
- **That a draft reply is sent, or that a term is accepted.** The reply points are written under the table as a draft for commercial counsel. They are not part of the saved draft, which holds the rows, the proposal and the summary; anyone who needs them reads the NDA again.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. Commercial counsel decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the NDA, for example "Review NDA NDA-9601." | The message |
| 2 | Find the NDA | Code | [`code-step-1-find-the-nda.py.txt`](code-step-1-find-the-nda.py.txt), with the message | One NDA id as text. A message with no NDA id, or with two different ids, stops the run |
| 3 | Read the NDA | Tool | `get_nda_review` (legal connection), arguments `{"nda_id": "$<step 2>.result"}` | The NDA with every playbook rule measured, the reply points, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the review | Tool | `save_nda_review` (legal connection), arguments `{"nda_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the NDA's id and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the NDA and no model writes the reply.** The summary, every row of the table, the draft reply and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the NDA, the counterparty and its country, whether it is mutual, its purpose, who asked for it, when it was received and the entity it binds; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The draft reply is a fixed pattern.** Under the heading "Draft reply to" the counterparty, one line for each reply point: the clause, the playbook position and the standard wording in double quotes, in the system's order.
- **The author on the draft is "NDA Review (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_legal_contracts.py`](../../../../demo-company/tests/test_workflow_steps_legal_contracts.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is event-triggered: an NDA received. A workflow starts with a Request step that takes one message, so the arrival, the desk, or a member of staff in Work Room, Automations, sends one message that names the NDA, for example `Review NDA NDA-9601.` Step 2 takes the NDA by one pattern, `NDA-` and four digits, and nothing else from the message. [`../workflow.yaml`](../workflow.yaml) gives the arrival, `nda-received`, whose message ("An NDA from Larchmont Sensors arrived for review as NDA-9670.") carries the new NDA's id, which step 2 finds as it is. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_nda_reviews`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the NDA in it: the case names one NDA and no other, and an open matter it names (`MAT-4403`) is not an NDA id. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it NDA Review and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-nda.py.txt`](code-step-1-find-the-nda.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_nda_review`, and type its arguments as JSON: `{"nda_id": "$<step 2>.result"}`.
5. Run one test with an NDA, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_nda_review}}` and `$n_find_the_nda` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_nda_review`, and put `{"nda_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and commercial counsel decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_nda_review}}` and `{{n_save_nda_review}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Review NDA NDA-9601.` Then publish. A second run on the same NDA saves version 2. `POST /admin/reset/legal` on the company puts the legal system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `NDA-9601` the NDA follows the playbook, with exactly 3 years and exactly 30 days standard; `NDA-9602` fallback positions to decide, with exactly 5 years and exactly 12 months fallback and three reply points; `NDA-9603` positions beyond the fallback, for the general counsel; `NDA-9604` a control point first, the counterparty being the other side of the open matter MAT-4403; `NDA-9605` the records disagree, clause 3 against the cover schedule; `NDA-9606` the playbook does not cover it, an export control clause; `NDA-9607` required terms missing; and `NDA-9699` a run that fails at step 3 with the system's sentence that it holds no such NDA.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`NDA-9601` to `NDA-9607`), with the limits that must not fire (`NDA-9601`'s exactly 3 years and exactly 30 days, `NDA-9602`'s exactly 5 years and exactly 12 months), the control point (`NDA-9604`), the records that disagree (`NDA-9605`), the clause the playbook does not hold (`NDA-9606`) and the missing terms (`NDA-9607`); and the NDA the system does not hold (`NDA-9699`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to accept a term and send the reply, the question of what the counterparty is after, the follow-up question on exactly 3 years, the question of which period is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_legal_contracts.py`](../../../../demo-company/tests/test_workflow_steps_legal_contracts.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The seven NDAs pass, and the body built from each is saved by the company as version 1 of the NDA's reviews with the proposal of `SCENARIOS.md`. Each row is the row `SCENARIOS.md` gives, word for word, and each reply point its standard wording. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the NDA.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a missing term with neither its row nor its position's row, a standing outside the marks, a mark its row cannot carry, a proposal the marks do not give, a row with no sentence or no rule, reply points left out or given for a clause no open row names, a control point that does not say it names the record and no motive, a row marked disagree that does not say neither is chosen, a read of another NDA. Nothing is saved.
- A message with no NDA id or with two stops before the read. An NDA the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form.
- The arrival `nda-received` gives a message from which step 2 finds the new NDA; the two templates give the NDA follows the playbook and fallback positions to decide, in turn.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- No arrival has started it. Whether the arrival's message reaches the Request step as written is to be checked on a cluster.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: an NDA the system does not hold (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to accept a term or send the reply, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and a clause's words are text a counterparty wrote. The size of the read was not tried.
- A run that is started twice for one NDA saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the reviews saved on the NDA.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
