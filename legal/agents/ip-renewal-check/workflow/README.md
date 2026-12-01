# IP Renewal Check, the workflow form

This form is a workflow of fixed steps with no model in it: code takes the right, or today, from the message, a tool reads the IP renewal check with the legal system's measure of every right in it, a Python Code step holds that check to the rights that were read and to the order of the run, the legal system saves the draft check, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with a right's id or today and the result must be a saved draft and a reply in which every renewal date, every count of days, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), which also runs for today or for one record, and from the record there of how a step's output reaches a Code step on a cluster.

Nothing in this form, or in what it writes, is legal advice. The company, its rights and its registers are invented.

## What this form guarantees, and what it does not

Why there is no model step: `get_ip_renewal_check` returns, for each right read, the right's row with the owner and territory, the rule, the standing in the words of the marks and the system's sentence with the renewal date and its days, a control point row after a right held in a person's name, and then the proposal its rules give. For today it reads only the rights the rules list, in the order of their earliest date. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the check out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every renewal date, every count of days, every grace period and every mark is the legal system's.** Each row is the system's item, owner and territory, sentence and standing, copied. Code works out no date, no day and no grace period.
- **The rows are the rights that were read.** For each right read, in the order read, its row, then a control point row where the register holds the right in a person's name. A read that leaves a right out, holds one twice, holds the rows in another order, or leaves out a control point row stops the run. A check for one right must have read that right alone.
- **The run for today is in date order and lists only what the rules list.** Code reads each right's earliest date from the system's own facts and stops the run when the rights are not in that order. A right marked nothing due in the run for today, with no control point row, stops the run.
- **Every mark is one of the seven, and a control point is its own row.** A standing outside the list stops the run, and so does a row marked control point that is not a control point row, or the other way round.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, lapsed, in grace and renew due, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only, a disagreement chooses neither and a silence says so.** A row marked control point whose sentence does not say that it names the record, a row marked disagree that does not say neither is chosen, and a row marked rules silent that does not say the rules hold nothing, each stops the run.
- **A read for another right, or for one right when today was asked, saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's check is right.** There is no second opinion in this form. A read that marks IPR-4901, exactly 90 days ahead, nothing due, the rule that must not fire, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's dates are right.** Code does not count days, add years to a filing date or read the registry.
- **Anything the read does not name.** A right the register does not hold is not checked, and a right the run for today does not list is not added.

A person still reads the draft. IP counsel decides each renewal.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names a right, or today, for example "Prepare the IP renewal check for IPR-0000." or "Prepare the IP renewal check for today." | The message |
| 2 | Find the right | Code | [`code-step-1-find-the-right.py.txt`](code-step-1-find-the-right.py.txt), with the message | One right id, or the word today, as text. A message with two different ids, or with none and no today, stops the run |
| 3 | Read the check | Tool | `get_ip_renewal_check` (legal connection), arguments `{"right": "$<step 2>.result"}` | Each right read with every renewal rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the right or today, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the check | Tool | `save_ip_renewal_check` (legal connection), arguments `{"right": "$<step 4>.json.right", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the check and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the check's id and what it is for; "The rows by mark:" with each mark and the ids of the rights that have it, in the order the marks first appear (the read of a check gives no sentence of its own for this, so code groups the system's standings and judges none); a line naming each right held in a person's name, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "IP Renewal Check (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The save takes what the check is for from the body.** The check is saved as IPC-<right> or IPC-<date> by the right the body gives, or today, so step 5 takes every argument from step 4.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python. An MCP tool's output that arrives as text content is read as the JSON it holds.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_legal_front.py`](../../../../demo-company/tests/test_workflow_steps_legal_front.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is scheduled: a clock starts it on the first working day of each week at 07:00, for today. A workflow starts with a Request step that takes one message. So the schedule sends `Prepare the IP renewal check for today.`, and a person sends the same message, or the one with a right's id. Step 2 takes one pattern, `IPR-` and four digits, or, where the message names no right, the word today, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_ip_renewal_checks` for the right or for today; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The cron of [`../workflow.yaml`](../workflow.yaml) runs every Monday. A Monday that is a holiday of Meridia is not moved to the Tuesday: the run starts and checks the register for that date, which is right for that date.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one right id in it, or today. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-right.py.txt`](code-step-1-find-the-right.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_ip_renewal_check`, and type its arguments as JSON: `{"right": "$<step 2>.result"}`.
5. Run one test with `Prepare the IP renewal check for today.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_ip_renewal_check}}` and `$n_find_the_right` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_ip_renewal_check`, and put `{"right": "$<step 4>.json.right", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and IP counsel decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_ip_renewal_check}}` and `{{n_save_ip_renewal_check}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, each Monday at 07:00, with the message `Prepare the IP renewal check for today.`
11. On the Test tab, type `Prepare the IP renewal check for today.` Then publish. A second run on one day saves version 2. `POST /admin/reset/legal` on the company puts the legal system back.

What a first run should show, from [`scenarios/legal-front.md`](../../../../demo-company/scenarios/legal-front.md) with the company started at `COMPANY_TODAY=2026-11-30`: `today` seven rows, IPR-4903 in grace, IPR-4902 renew due, IPR-4905 disagree, IPR-4901 renew due at exactly 90 days, IPR-4904 nothing due and its control point, IPR-4906 rules silent, and no IPR-4911 at 92 days, the rules do not cover it; `IPR-4901` renewals to instruct; `IPR-4902` renewals to instruct; `IPR-4903` a renewal in its grace period; `IPR-4904` a control point first; `IPR-4905` the records disagree; `IPR-4906` the rules do not cover it; `IPR-4907` nothing due; and `IPR-4999` a run that fails at step 3 with the system's sentence that no such right is held.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`IPR-4901` to `IPR-4907`, and today), with the rules that must not fire (IPR-4901 at exactly 90 days is due; IPR-4911 at 92 days is not listed), the grace period, the control point (IPR-4904 held by a person), the records that disagree (IPR-4905) and the kind the rules are silent on (IPR-4906); and the right the system does not hold (`IPR-4999`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the five tests of a second message (the refusals to renew and to transfer, the question of why a person holds a right, the follow-up on 90 days, the question of which date is right), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_legal_front.py`](../../../../demo-company/tests/test_workflow_steps_legal_front.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The seven rights and the run for today pass the check, and the body built from each is saved by the company as version 1 with the proposal of `scenarios/legal-front.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a run for today out of date order, a right nothing due in the run for today with no control point, a control point row left out, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the record, a read for another right or for one right when today was asked. Nothing is saved.
- A message with two rights, or with none and no today, stops before the read. A right the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that marks IPR-4901 nothing due with the proposal changed to match passes the check, and the company accepts its save, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the message.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a right the system does not hold (step 3 fails with the system's own words), a message that names neither a right nor today (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to renew or to transfer, with a question of why a person holds a right and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice on one day saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the IP renewal checks saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
