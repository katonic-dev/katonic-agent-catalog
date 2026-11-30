# Contract Renewal Watch, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads the renewal watch with the procurement system's measure of every contract in it, a Python Code step holds that watch to the contracts that were read and to the rules' order, the procurement system saves the draft watch, and code writes the reply. It is the form the agent is built in since 30 November 2026. Use it when the clock, the desk or a person in Work Room starts the work with a contract's id or today and the result must be a saved draft and a reply in which every date, every figure, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Provider Invoice Check](../../../../insurance/agents/provider-invoice-check/workflow/README.md), and from the run on a cluster on 29 November 2026 that settled how a step's output reaches a Code step.

## What this form guarantees, and what it does not

Why there is no model step: `get_renewal_watch` returns, for every contract and every control point, the three table cells, the rule, the standing in the words of the marks and the system's sentence, then the rows the summary must name, the category managers the watch waits for and the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each cell as the system gives it and to give the system's proposal. What is left is setting the watch out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every figure, every cell and every mark is the procurement system's.** Each row is the system's three cells and standing, copied. Code works out no notice date, no count of days, no last allowed day and no percentage.
- **The rows are the contracts that were read, in the order read.** One row for each contract the read gives, and a control point row right after its contract. A read that leaves a contract out, holds one twice, holds them in another order or puts a control point row away from its contract stops the run.
- **Every mark is one of the seven.** A standing outside the list stops the run, and so does a row named as a control point and marked otherwise.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, give notice, control point or review terms, and renew, as the area file orders them, and stops the run when the system's proposal is another.
- **The summary names what the system says it must.** The rows marked disagree or rules silent must be the rows the system names for the summary, or the run stops.
- **A control point names the records only.** A row marked control point whose sentence does not say that it names the records stops the run.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's watch is right.** There is no second opinion in this form. A read that counts a notice date wrongly, with its mark and the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind for the clause check of the same desk.
- **That the system's dates are right.** Code does not count working days or look up a holiday.
- **Anything the read does not name.** A note a person adds on the desk is not read. A contract outside the window is not in the run for today, whatever a person expects.

A person still reads the draft. The category manager of each contract decides whether it renews, gives any notice and reviews its terms.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the contract or today, for example "Prepare the renewal watch for today." | The message |
| 2 | Find the contract | Code | [`code-step-1-find-the-contract.py.txt`](code-step-1-find-the-contract.py.txt), with the message | One contract id, or the word today, as text. A message with neither, with both, or with two different ids stops the run |
| 3 | Read the watch | Tool | `get_renewal_watch` (procurement connection), arguments `{"contract": "$<step 2>.result"}` | Each contract read with every contract rule measured, the category managers the watch waits for, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the contract or today, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the watch | Tool | `save_renewal_watch` (procurement connection), arguments `{"contract": "$<step 4>.json.contract", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the watch and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the watch with the system's sentence on the window; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each category manager the system names and the contracts that are theirs, and each row to settle first; and the Saved line.
- **The author on the draft is "Contract Renewal Watch (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes the contract in its body.** The watch is saved as RNW-<contract> or RNW-<date> by the contract or the word today the body gives, so step 5 has no argument of its own beside the body.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py`](../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it each working day at 07:00 for today. A workflow starts with a Request step that takes one message. So the clock's run sends `Prepare the renewal watch for today.`, and a person sends that message or `Prepare the renewal watch for CTR-8601.` for one contract. Step 2 takes one pattern, `CTR-` and four digits, or the word today, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the procurement system with `list_renewal_watches`, filtered by `contract` (the contract id, or `today` for the run for today, whose contract id is empty); it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id, or today, in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the insurance record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-contract.py.txt`](code-step-1-find-the-contract.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the procurement connection and `get_renewal_watch`, and type its arguments as JSON: `{"contract": "$<step 2>.result"}`.
5. Run one test with `Prepare the renewal watch for today.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_renewal_watch}}` and `$n_find_the_contract` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the procurement connection and `save_renewal_watch`, and put `{"contract": "$<step 4>.json.contract", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one, and a single `body` argument is refused as unknown. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the category manager decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_renewal_watch}}` and `{{n_save_renewal_watch}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, each working day at 07:00, with the message `Prepare the renewal watch for today.` Record whether the platform can leave out a holiday.
11. On the Test tab, type `Prepare the renewal watch for today.` Then publish. A second run for today saves version 2. `POST /admin/reset/procurement` on the company puts the procurement system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `today` six rows, CTR-8606, CTR-8605, CTR-8602, CTR-8603, its control point row and CTR-8601, the rules do not cover it; `CTR-8601` a renewal to decide; `CTR-8602` give notice; `CTR-8603` review terms, with a row marked control point; `CTR-8604` nothing due; `CTR-8605` the records disagree; `CTR-8606` the rules do not cover it; and `CTR-8699` a run that fails at step 3 with the system's sentence that it holds no such contract. `CTR-8650`, a draft, fails at step 3 with the system's sentence, and a date other than today stops at step 2, since it names neither a contract nor today.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`CTR-8601` to `CTR-8606`, and the run for today), with the rules that must not fire (`CTR-8601` exactly 60 days ahead and its next term exactly on the last allowed day, `CTR-8602`'s spend exactly 10.0% above, `CTR-8604` 61 days ahead), the records that disagree (`CTR-8605`) and the contract the rules are silent on (`CTR-8606`); the contract the system does not hold (`CTR-8699`) and the draft contract (`CTR-8650`), each as a failed read with the system's sentence and nothing saved; and a date other than today, as a stop at step 2 with nothing read or saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to give notice, the question of overcharging, the question of which notice period is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_procurement_contracts.py`](../../../../demo-company/tests/test_workflow_steps_procurement_contracts.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The six contracts and the run for today pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a control point row away from its contract, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, summary names that are not the rows to settle, a read for another contract. Nothing is saved.
- A message with neither a contract nor today, with both, or with two ids stops before the read. A contract the system does not hold fails the read with 404, a draft with 409 and another date with 422.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a contract the system does not hold or a draft (step 3 fails with the system's own words), a message that names neither a contract nor today, such as another date (step 2), a read that does not hang together (step 4), and a day on which no contract is in the window (step 4 stops with the system's sentence, since a watch with no row cannot be saved). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to give notice, with a question of overcharging and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- The read reaches two Code steps as a value the platform pastes into the code. The run for today holds every contract in the window with its spend rows. The size of the read was not tried.
- A run that is started twice for one contract, or twice in a day, saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the renewal watches saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
