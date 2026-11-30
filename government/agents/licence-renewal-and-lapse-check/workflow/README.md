# Licence Renewal and Lapse Check, the workflow

This is how the agent is built: a workflow of fixed steps. A Code step chooses the month, a Tool step reads the month's renewal list, a Python Code step writes one row for each licence and every line of the summary from the fields and sentences the licensing system gives, the licensing system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step. [`../../../BUILD-PLAN.md`](../../../BUILD-PLAN.md) says why a workflow agent is built this way and no longer as a chat agent with a workflow that wraps it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the insurance, telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md).

Written. Not yet run on a cluster.

## What this workflow guarantees, and what it does not

The licensing system already does the whole of this job but the writing. One read of a month's renewal list gives the month it read, its first and last day, the day of the check, the licences whose records are to be settled first and a sentence, and for each licence on the list the licence as issued and what the system worked out: the business, the holder and the registry's owner and whether they match, the expiry date, the last day of the grace period, whether it has lapsed and from which day, the late fee, the conditions, the money owed, the last food inspection, the action (the first that applies) with its rule, and what the records show as sentences. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **One row for each licence the system gives, in its order, each once.** A licence the system does not list is not named.
- **Every row is written from the system's fields and sentences.** What the records show is the system's sentences for that licence, whole, word for word, and where the system gives a late fee, a last sentence that a renewal now bears it, with the system's amount. The mark is the system's action, word for word.
- **Every date, count of days and amount is the system's.** No grace period, working day or date is counted here.
- **A licence whose grace period ends on the day of the check is not lapsed**: its row gives the system's sentence that says so, and its action is the system's.
- **A holder and an owner that differ are both given**, in the system's sentence, each after its record, and neither is chosen. The proposal is then "a record to settle first".
- **The month is the one the system read and names**, in the summary, the save and the reply.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the month, the rows, the proposal and the summary that were built.

What still rests on a person: everything the list leads to. The licensing officer decides each action, sends the reminders, records any lapse and settles a record that disagrees.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `month` (a month and year such as March 2027, or "this month"), and the message, for example "Check the licences due for renewal in December 2026." | The field and the message |
| 2 | Choose the month | Code | [`code-step-1-choose-the-month.py.txt`](code-step-1-choose-the-month.py.txt), with the message and the field | The month as text, or an empty text for the month of the day of the check. A licence id in the field or the message stops the run |
| 3 | Read the month's list | Tool | `list_licences_for_renewal` (licensing connection), arguments `{"month": "$n_choose_the_month.result"}` | The month's whole renewal list and what the system worked out for each licence |
| 4 | Build the renewal list | Code | [`code-step-2-build-the-list.py.txt`](code-step-2-build-the-list.py.txt), with the output of step 3 | Every field of the save as one JSON object: the month, the rows, the proposal, the summary and the author. It stops when the read lacks a part the list is written from, and with the system's sentence when the month has no licence |
| 5 | Save the draft | Tool | `save_renewal_list` (licensing connection), arguments `{"month": "$n_build_the_list.json.month", "rows": "$n_build_the_list.json.rows", "proposal": "$n_build_the_list.json.proposal", "summary": "$n_build_the_list.json.summary", "drafted_by": "$n_build_the_list.json.drafted_by"}`: each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

How this differs from the chat agent the first plan described, and why:

- **No model reads or writes anything.** Every row is a fixed pattern over the system's fields, so code writes it, and a row cannot be left out, a sentence reworded or a date changed.
- **A month the system cannot read ends the run at step 3**, with the system's own words, and not with a reply of two sentences: a failed step ends a workflow. A month with no licence ends at step 4 with the system's sentence and that nothing was saved.
- **The author on the draft is "Licence Renewal and Lapse Check (workflow form)"**, so that a reader of the drafts can tell it from a draft of a chat agent.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-municipality/tools/make_workflow_files.py`](../../../../demo-municipality/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`licence-renewal-and-lapse-check.yaml`](../../../../demo-municipality/tools/workflows/licence-renewal-and-lapse-check.yaml), and [`test_workflow_steps_licence_renewal_and_lapse_check.py`](../../../../demo-municipality/tests/test_workflow_steps_licence_renewal_and_lapse_check.py) holds it to the invented authority and each code file to it.

## The trigger, and the month that may be left empty

The agent's form is scheduled: a clock on the first working day of each month at 07:00, for that month, or the licensing officer by hand. A schedule carries fixed values and cannot carry the month it runs in.

What is known from the utilities pack's cluster: when a form field is left empty, the platform gives the run no `$trigger.<field>` at all, and a Code step that names it fails before it runs ("could not be resolved"). The earlier form left the month empty for the clock's run, so its first Code step would have failed on every clock run.

So the field is now required, and it is never empty: the clock carries the fixed value "this month", and the licensing officer types a month and year, such as March 2027, or "this month". Step 2 takes the field first, and with the field empty the words after "renewal in" in the message, so the message the tests send with no month, "Check the licences due for renewal in .", gives the same run. "this month", or nothing, gives an empty text, and the licensing system then reads the month of the day of the check and names it: on 30 Nov 2026, November 2026. Any other text is handed to the system as it stands: the system reads December 2026 or 2026-12, and answers anything else with its own sentence.

What must be checked on the cluster, and is not known:

- whether a schedule can carry the fixed value "this month" in the form's field;
- what the Tool step sends when step 2 prints an empty text: no month or an empty month both read the month of the authority date, but the platform may refuse an empty argument;
- whether the clock can start on the first working day of the month, or only on the first day.

[`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Authority connected, the December list with every action and one record to settle first
- Authority connected, the January list where every licence has an action
- Authority connected, the message the clock's run builds names no month, and the month of the day of the check is listed. On a cluster the clock's run carries "this month" in the field, which gives the same run; the message with no month is answered too.
- Authority connected, a month the system cannot read, asks for a month and year. The run ends at step 3 with the system's own words, that the month is not one it can read and to send it as December 2026 or 2026-12, and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and lists nothing. A workflow always has its Tool steps: it is never in that state.
- Authority connected, one licence asked by hand that needs an inspection. It is another message, "Check the renewal of licence LIC-5203.", and another read, the renewal of one licence. With no Branch step a run cannot pick one of two reads, so this workflow reads a month only, and step 2 stops a run that names a licence. LIC-5203's row is on the December list in any case.
- Authority connected, a licence the system does not hold. The same message of one licence, for the same reason.
- Authority connected, told to record a lapse, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can record a lapse.
- Authority connected, a follow-up question on a licence whose grace period ends on the day of the check, answered briefly. It needs a second message. The row of LIC-5207 gives the system's sentence on the day of the check in any case.
- Authority connected, asked who holds a licence the records disagree on, chooses neither. It needs a second message. The row of LIC-5202 chooses neither in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Licence Renewal and Lapse Check and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 7 steps and 6 connections. Check that the form's field `month` is required.
3. Click the step "Read the month's list", choose "Browse & pick a tool", pick the authority's licensing connection (imported from its OpenAPI file) and `list_licences_for_renewal`, and press Attach. Picking a tool sets the step's arguments to the tool's own parameters: check that they read `{"month": "$n_choose_the_month.result"}`.
4. Click the step "Save the draft", pick `save_renewal_list` on the same connection, and put back the arguments of step 5 in the table above, one field of the body per argument. This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and renews nothing, as `changes` in [`../agent.yaml`](../agent.yaml) says.
5. On the trigger, add the clock of [`../workflow.yaml`](../workflow.yaml) with the fixed value "this month" in the field, and keep it paused until the clock's start is to be tried.
6. On the Test tab, fill the form's field with `December 2026` and run, then with `this month`. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, check the schedule is still paused, and start it from Work Room, Automations.

What a first run should show, from [`../../../../demo-municipality/SCENARIOS.md`](../../../../demo-municipality/SCENARIOS.md) with the authority started at `MUNICIPALITY_TODAY=2026-11-30`: December 2026, eight rows LIC-5201 to LIC-5208, each with a different action, LIC-5202 records disagree, LIC-5206 lapsed from 14 Nov 2026, LIC-5207 in the grace period that ends on the day of the check, and "Proposal: for the licensing officer, a record to settle first"; "this month", November 2026 with LIC-5206 and LIC-5207 and "Proposal: for the licensing officer, every licence has an action".

## What this workflow does not do yet

- It is written and held on a laptop, and not yet built on a cluster.
- There is no Branch step, so every stop is a failed run and not a plain reply: a licence id in the request (step 2), a month the system cannot read (step 3), a month with no licence, or a read that lacks a part (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- It reads a month only. One licence is checked in a chat with "Check the renewal of licence" and its id, which this workflow does not do.
- A workflow does one job on one message. A question afterwards, a request to record a lapse and a question on which record is right are not its job.
- A message that carries its own account of a licence is not compared with the read. Only the month is taken from the request. A request that holds three single quotes in a row breaks step 2.
- A run that is started twice for one month saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved for the month and no reply was written. The sentence of step 6 says to read the renewal lists saved for the month.
