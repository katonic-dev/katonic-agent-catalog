# Renewal Preparation, the workflow form

This form is a workflow of fixed steps with no model in it: a tool reads one maintenance subscription's renewal with the sales system's measure of every check, a Python Code step holds that renewal to the six checks in their order and to the rules' order, the sales system saves the draft renewal, and code writes the reply. It is the form the agent is built in. Use it when the clock, the desk or a person in Work Room starts the work with a subscription's id and the result must be a saved draft and a reply in which every date, every figure, every mark and the proposal are the system's. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the procurement pack's workflow folders, for example [Contract Renewal Watch](../../../../procurement/agents/contract-renewal-watch/workflow/README.md), and from the record there of how a step's output reaches a Code step on a cluster.

## What this form guarantees, and what it does not

Why there is no model step: `get_renewal_preparation` returns, for each of the six checks (term and notice, renewal type, usage, price, support cases, usage record), the rule, the standing in the words of the marks and the system's sentence with every date, rate and amount, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to give each sentence as the system gives it and to give the system's proposal. What is left is setting the renewal out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, every rate, every amount and every mark is the sales system's.** Each row is the system's name, sentence, rule and standing, copied. Code works out no notice date, no usage rate, no uplift and no price.
- **The rows are the six checks, each once, in their order.** A read that leaves one out, holds one twice or holds them in another order stops the run.
- **Every mark is one of the ten.** A standing outside the list stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, and low use or review, as the area file orders them, and stops the run when the system's proposal is another.
- **A control point names the records only, a disagreement chooses neither and a silence says so.** A row marked control point whose sentence does not say that it names the records, a row marked disagree that does not say neither is chosen, and a row marked rules silent that does not say the rules hold nothing, each stops the run.
- **A read for another subscription saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's renewal is right.** There is no second opinion in this form. A read that calls low use within and two open cases met, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That the system's dates and prices are right.** Code does not count the notice period or apply the index.
- **Anything the read does not name.** A note a person adds on the desk is not read. A clause of the signed contract that the system does not hold is not in the renewal.

A person still reads the draft. The renewals manager decides the renewal.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the subscription, for example "Prepare the renewal of SUB-0000." | The message |
| 2 | Find the subscription | Code | [`code-step-1-find-the-subscription.py.txt`](code-step-1-find-the-subscription.py.txt), with the message | One subscription id, as text. A message with none, or with two different ids, stops the run |
| 3 | Read the renewal | Tool | `get_renewal_preparation` (sales connection), arguments `{"subscription_id": "$<step 2>.result"}` | The subscription with every renewal rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the result of step 2 | The body of the save as one JSON object: the subscription, one row for each row the system gives, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the renewal | Tool | `save_renewal_preparation` (sales connection), arguments `{"subscription_id": "$<step 4>.json.subscription_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

How this differs from the chat form, and why:

- **No model reads the renewal and no model writes the reply.** The summary, every row of the table and the last line are a fixed pattern over fields of the system's answer.
- **The summary is a fixed pattern.** Its lines are the subscription with its account and customer; "The rows by mark:" with the system's own sentence; a line naming each control point, only where there is one; who decides, with each row to settle first; and the Saved line.
- **The author on the draft is "Renewal Preparation (workflow form)"**, so that a reader of the drafts can tell the two forms apart.
- **The summary names the account and the customer by their ids.** The read gives the account's name only inside a row's sentence, so code gives the ids it holds and invents no name.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_sales_renewal_preparation.py`](../../../../demo-company/tests/test_workflow_steps_sales_renewal_preparation.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "scheduled": a clock starts it each day at 07:00, once for each subscription whose notice date falls in the next 90 days. A workflow starts with a Request step that takes one message, and fixed steps cannot pick the subscriptions themselves. So each schedule carries one subscription and sends `Prepare the renewal of SUB-2301.`, and the renewals manager sets a schedule for each subscription that comes up (the company's `list_subscriptions` gives each subscription's term and notice period) and pauses it once the renewal is decided. A person sends the same message for one subscription. Step 2 takes one pattern, `SUB-` and four digits, and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the sales system with `list_renewal_preparations` for the subscription; it lists one item for each version, oldest first, so the last item is the newest draft with its rows, proposal and summary.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one subscription id in it. A note sent back from the desk is not read: this form has no model step to give it to, and a run with a note saves the same draft again.

This has not been tried. Until the clock has started it on a cluster, start it by hand with the message above.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

These steps follow the procurement pack's record. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-subscription.py.txt`](code-step-1-find-the-subscription.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the sales connection and `get_renewal_preparation`, and type its arguments as JSON: `{"subscription_id": "$<step 2>.result"}`.
5. Run one test with `Prepare the renewal of SUB-2301.`, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_renewal_preparation}}` and `$n_find_the_subscription` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the sales connection and `save_renewal_preparation`, and put `{"subscription_id": "$<step 4>.json.subscription_id", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. Each argument names one field of the Code step's JSON (`.json.<field>`): on a cluster the MCP tool takes the body's fields one by one. This tool writes. Before publishing, either put an Approve step before it or have an admin add a tool approval policy that auto-approves it. This pack auto-approves it, because it saves a draft only and the renewals manager decides afterwards: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_renewal_preparation}}` and `{{n_save_renewal_preparation}}`.
9. Set the Output step to the result of the last Code step.
10. Set the trigger to a schedule, each day at 07:00, one schedule for each subscription coming up with the message `Prepare the renewal of` and the subscription's id.
11. On the Test tab, type `Prepare the renewal of SUB-2301.` Then publish. A second run for one subscription saves version 2. `POST /admin/reset/sales` on the company puts the sales system back.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `SUB-2301` usage exactly 50.0%, not low use, renew as it stands; `SUB-2302` low use, a capped uplift and two cases open, renew with a review; `SUB-2303` the usage record changed by the account's owner after it closed, a control point first; `SUB-2304` the record and the signed contract disagree on the end date; `SUB-2305` month to month, the rules do not cover it; and `SUB-2399` a run that fails at step 3 with the system's sentence that it holds no such subscription.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`SUB-2301` to `SUB-2305`), with the rule that must not fire (usage exactly 50.0%), the notice date of today, the capped uplift, the control point (the usage record changed by EMP-3353), the records that disagree (the record and clause 4 of the signed contract) and the subscription the rules are silent on (month to month); and the subscription the system does not hold (`SUB-2399`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the four tests of a second message (the refusal to send the renewal quote, the question of protecting the renewal, the question of which end date is right, the follow-up question), since a workflow holds no conversation: each is the chat form's job.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_sales_renewal_preparation.py`](../../../../demo-company/tests/test_workflow_steps_sales_renewal_preparation.py) against the invented company at `COMPANY_TODAY=2026-11-30`.

- The five subscriptions pass the check, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md`. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the case.
- Reads that do not hang together are refused, each with a sentence that names the fault: a row missing, a row twice, rows out of order, a standing outside the marks, a proposal the marks do not give, a row with no sentence, a control point that does not say it names the records only, a disagreement that does not say neither is chosen, a silence that does not say the rules hold nothing, a read for another subscription. Nothing is saved.
- A message with no subscription, or with two, stops before the read. A subscription the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold the rows and the proposal that were sent. A save held for an administrator's approval gives the Saved line that says so.
- A read that calls SUB-2302's low use within and its two open cases met, with the proposal changed to match, passes the check, as this form's limit says.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or that the clock fills the field.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- It does not choose the subscriptions whose notice date falls in the next 90 days. Each schedule carries one subscription, set by hand.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a subscription the system does not hold (step 3 fails with the system's own words), a message that names no subscription (step 2) and a read that does not hang together (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to send the renewal quote, with a question of protecting the renewal and with nothing connected are the chat form's job. This form answers none of them.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one subscription saves two drafts, version 1 and version 2, and the daily clock saves a new version each day until the schedule is paused. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the renewals saved.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
