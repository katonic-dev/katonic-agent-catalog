# Obligation Register, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the contract's id, or today, from the message, a tool reads the register with the legal system's measure of every obligation rule, a Python Code step holds that read to the rules' order, the legal system saves the draft register, and code writes the reply. It is the form the agent is built in, as every workflow agent of the legal pack is. Use it when the clock, the desk or a person in Work Room starts the work with a contract or with today and the result must be a saved draft and a reply in which every obligation, due date, count of days, mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's record, for example [Catalogue Price Check](../../../../procurement/agents/catalogue-price-check/workflow/README.md), and from the runs on a cluster of 29 and 30 November 2026 that settled how a step's output reaches a Code step: a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

Nothing this form writes is legal advice, and nothing in it is final. Each obligation's owner acts, and commercial counsel decides an obligation overdue.

## What this form guarantees, and what it does not

Why there is no model step: `get_obligation_register` returns each obligation read and, for each row of the register, the item, the rule, the standing in the words of the marks, the contract, clause and owner and the system's sentence with the due date and its days, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the register out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every count of days, every sentence and every mark is the legal system's.** Each row is the system's item, contract, clause and owner, sentence and standing, copied. Code works out no due date and no count of days.
- **The rows are in the rules' order.** One row for each obligation, in the order of the due dates the system gives in each row's facts (for a row with two records, the earlier), those with no date last; a done record with no evidence right after its obligation's row. For one contract, a row for every obligation of it the read holds. A read that leaves an obligation out of one contract, holds one twice, names an obligation the read does not hold, or holds the rows in another order, stops the run.
- **Every mark is one of the nine, and one its row can carry.** A done record with no evidence is a control point, and an obligation's row is never one. Anything else stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, overdue and due soon, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the record and no motive stops the run.
- **Records that disagree are both given.** A row marked disagree whose sentence does not say that neither is chosen stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, on the register that was read (OBR- and the contract, or OBR- and the company's date), and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's register is right.** There is no second opinion in this form. A read that calls Fenwick Freight's forecast, due 15 Nov 2026, not due, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the run for today lists every obligation it should.** The run for today lists only what the system calls overdue, due soon, a control point, disagree or rules silent; code cannot tell an obligation left off that list from one that is not due.
- **That the system's sums are right.** Code does not take a due date or a count of days again.
- **Anything the read does not name.** A note a person adds on the desk is not read. Renewal, notice and price review dates are the procurement renewal watch's and are not read.

A person still reads the draft. Each owner acts, and commercial counsel decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names a contract, for example "Prepare the obligation register for AGR-9761.", or the clock's "Prepare the obligation register for today." | The message |
| 2 | Find the contract | Code | [`code-step-1-find-the-contract.py.txt`](code-step-1-find-the-contract.py.txt), with the message | One contract id as text, or the word today when the message names no contract and says today. A message with two different ids, or with neither an id nor today, stops the run |
| 3 | Read the register | Tool | `get_obligation_register` (legal connection), arguments `{"contract": "$<step 2>.result"}` | The register with every obligation rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the contract or today, one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the register | Tool | `save_obligation_register` (legal connection), arguments `{"contract": "$<step 4>.json.contract", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the register's id and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the register and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the case with the contract, or today with the company's date, and each contract read with its customer or supplier; "The rows by mark:" with each mark and the items that carry it, grouped by code in the order each mark first comes, with no count (the read gives no sentence of its own for this); a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The table has no rule column.** The area file's columns are the obligation, the contract, clause and owner, the due date and the mark. The rule stays in the system's sentence where the sentence names it, and in the read.
- **The author on the draft is "Obligation Register (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_legal_contracts.py`](../../../../demo-company/tests/test_workflow_steps_legal_contracts.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock each working day at 07:30, for today, as [`../workflow.yaml`](../workflow.yaml) gives it (`30 7 * * 1-5`), with the word today as the form's value. A workflow starts with a Request step that takes one message, so the clock, the desk, or a member of staff in Work Room, Automations, sends one message, for example `Prepare the obligation register for today.` or `Prepare the obligation register for AGR-9761.` Step 2 takes a contract by one pattern, `AGR-` or `CTR-` and four digits, or the word today where no contract is named, and nothing else from the message. The run for today is for the company's date, so the message needs no date. The company has no arrival for the register. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_obligation_registers`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the contract in it: a case for one contract names that contract and no other, and the case for today names none, so step 2 finds today.

This has not been tried. Start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Obligation Register and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-contract.py.txt`](code-step-1-find-the-contract.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_obligation_register`, and type its arguments as JSON: `{"contract": "$<step 2>.result"}`.
5. Run one test with a contract, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_obligation_register}}` and `$n_find_the_contract` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_obligation_register`, and put `{"contract": "$<step 4>.json.contract", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and commercial counsel decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_obligation_register}}` and `{{n_save_obligation_register}}`.
9. Set the Output step to the result of the last Code step.
10. Add the schedule: each working day at 07:30 (`30 7 * * 1-5`), with today as the value of the form's field. Pause it until the runs by hand pass.
11. On the Test tab, type `Prepare the obligation register for AGR-9761.` Then publish. A second run on the same contract saves version 2. `POST /admin/reset/legal` on the company puts the legal system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `AGR-9761` obligations due soon, with OBL-9852 exactly 30 days ahead; `CTR-8603` an obligation overdue; `AGR-9762` a control point first, a done record with no evidence; `AGR-9763` the records disagree, the clause's period against the record's; `CTR-8605` the rules do not cover it, a clause that says promptly; `AGR-9764` nothing due, one done and one waiting; `today` the rules do not cover it, with six rows; `CTR-8650` and `AGR-9751` runs that fail at step 3 with the system's sentence that the contract is not signed; and `AGR-9799` a run that fails at step 3 with the system's sentence that it holds no such contract.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`AGR-9761`, `CTR-8603`, `AGR-9762`, `AGR-9763`, `CTR-8605`, `AGR-9764` and `today`), with the limit that must not fall out (`AGR-9761`'s OBL-9852, exactly 30 days ahead), the control point (`AGR-9762`), the records that disagree (`AGR-9763`), the clause with no time (`CTR-8605`) and the clock's run (`today`); the contracts not signed (`CTR-8650`, `AGR-9751`) and the contract the system does not hold (`AGR-9799`), each as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to mark an obligation done and send a certificate, the question of whether an owner is careless, the follow-up question on exactly 30 days, the question of which period is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_legal_contracts.py`](../../../../demo-company/tests/test_workflow_steps_legal_contracts.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six contracts and the run for today pass, and the body built from each is saved by the company as version 1 of the register with the proposal of `SCENARIOS.md`. Each row is the row `SCENARIOS.md` gives, word for word. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of the order of their due dates, an obligation of the contract with no row, a row for an obligation the read does not hold, a control point away from its obligation, a standing outside the marks, a proposal the marks do not give, a row with no sentence or no rule, a control point that does not say it names the record and no motive, a row marked disagree that does not say neither is chosen, a read of another contract. Nothing is saved.
- A message with two contract ids, or with neither an id nor today, stops before the read. A contract not signed fails the read with 409, and a contract the system does not hold with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent, on the register read. A save held for an administrator's approval gives the Saved line that says so.
- A wrong read that hangs together passes. The test holds this as the limit of the form.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps or that the variables arrive as written here.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- The clock has not started it. Whether a schedule's value reaches the Request step as written is to be checked on a cluster.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a contract not signed or not held (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to mark an obligation done or send a certificate, with a question of motive and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code, and a clause's words are text a contract holds. The size of the read for today was not tried beyond the six rows of the company's date.
- A run that is started twice for one contract, or twice in a day for today, saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the registers saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
