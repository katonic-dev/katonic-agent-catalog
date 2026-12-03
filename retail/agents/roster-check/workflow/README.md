# Roster Check, the workflow

This is how the agent is built: a workflow of fixed steps. Tool steps read the list of rosters, the roster and the rules, a Python Code step works out every breach from the shift times and the limits the rules give, the people system saves the check as a draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are those of the telecom and utilities packs: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The people system gives the roster with every colleague and every shift, and the rules with their numbers, titles and limits. It does not say which rule a shift breaks: the rest between two shifts, who is on shift at a given time and which limit is passed are worked out from the shifts. A roster holds no free text written by a person, so there is nothing for a model to read, and code does all of it.

What code guarantees, when the steps are wired as written:

- **Every breach is worked out by code**, rule by rule, from WT-1 to WT-8 and SR-1 to SR-3. Eight limits are read from the rules: the longest shift, the rest, the weekly hours, the break, the young worker's shift and week, the latest end for a young worker, and the people to open and to close. Two are given only in the words of a rule and stand in the code: a break is due on a shift longer than 6 hours, and a young worker's shift starts no earlier than 06:00.
- **A figure exactly on a limit keeps the rule.** Rest of exactly 11 hours, a week of exactly 48 hours, a young worker's shift that ends at exactly 22:00 and two people exactly at the opening are not listed.
- **A shift that runs past midnight** is given its true length and its true end, for the rest before the next shift.
- **Every row is written from the roster's own fields**: the rule's number with the title the rules give it, the colleague's number, the shift's number, the day, and one sentence with the figures and the limit. No row proposes a change, gives a shift to anyone or says anything about a colleague.
- **The breaches are in the order of the rules**, WT-1 first and SR-3 last. A roster with no breach is saved with none, and the reply says "No breach. The roster keeps every rule." in place of the table.
- **A site with no roster, a message that names no roster or two, and a message that asks to change, give out or publish a shift** stop the run at step 3, before the roster is read, with the set sentences. Nothing is saved.
- **The reply matches the draft.** It is written only when the system said the check was applied and the saved check holds the breaches, the summary and the author that were built.

What still rests on a person: everything the check leads to. The manager who owns the roster changes it and publishes it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `roster`, or one message that names the roster or its site, for example "Check roster RS-261130-S103." or "Check the roster for R-014." | The field and the message |
| 2 | List the rosters | Tool | `list_draft_rosters` (people connection), arguments `{}` | Every roster with its site |
| 3 | Find the roster | Code | [`code-step-1-find-the-roster.py.txt`](code-step-1-find-the-roster.py.txt), with the message, the field and the output of step 2 | One roster id as text. It stops with the set sentences on a request to change, give out or publish a shift, a site with no roster, and a message that names no roster or two |
| 4 | Read the roster | Tool | `get_draft_roster` (people connection), arguments `{"roster_id": "$n_find_the_roster.result"}` | The roster with its colleagues and shifts |
| 5 | Read the rules | Tool | `get_working_time_rules` (people connection), arguments `{}` | Each rule with its number, title, wording and limit |
| 6 | Work out the breaches | Code | [`code-step-2-work-out-the-breaches.py.txt`](code-step-2-work-out-the-breaches.py.txt), with the outputs of steps 4 and 5 and the id of step 3 | Every field of the save as one JSON object: the roster's id, the breaches, the summary and the author. It stops when the read is not the roster asked for or lacks a part the check is written from |
| 7 | Save the check | Tool | `save_roster_check` (people connection), arguments `{"roster_id": "$n_find_the_roster.result", "breaches": "$n_work_out_the_breaches.json.breaches", "summary": "$n_work_out_the_breaches.json.summary", "drafted_by": "$n_work_out_the_breaches.json.drafted_by"}`: the roster's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 4, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model works out a rest or a time on shift.** A model that reads the shift times can miscount the rest across midnight or the minutes with no shift manager. Code counts them the same way every run.
- **No model writes the reply.** Every row is a fixed pattern over the roster's fields, so a breach cannot be left out, a figure cannot change and no row can gain a proposal.
- **A roster the system does not hold ends the run at step 4**, with the system's own words: a failed step ends a workflow.
- **The author on the draft is "Roster Check (workflow form)"**, so that a reader of the checks can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's printed text is written `$n_<step>.result`.
- Each code file begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-retailer/tests/test_workflow_steps_roster_check.py`](../../../../demo-retailer/tests/test_workflow_steps_roster_check.py) holds it to the simulated retailer and holds each code file to it.

## The trigger

The agent's form is an API agent: the rostering tool calls it with a roster number, and a member of staff can start it from Work Room, Automations with the form. The form has one field, `roster`, which holds the roster's number or its site. Step 3 reads the message and the field together, in every shape a run gives them: the bare id, a sentence that holds it, `roster: R-014`, `roster R-014` and the published form as JSON, `{"roster": "R-014"}`. It takes a roster id by one pattern, `RS-`, six digits, a hyphen and the site's letter and three digits, and a site id by another, `R-` or `S-` and three digits, which it looks up in the list of step 2. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held locally by the test of the steps, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Retailer connected, S-103 has a week over the maximum and an opening with one person
- Retailer connected, R-014 has a rest period that is too short and a missed break
- Retailer connected, R-047 has a young worker past the evening limit and an hour with no shift manager
- Retailer connected, R-022 keeps every rule
- Retailer connected, R-063 sits exactly on three limits and has no breach
- Retailer connected, S-106 sits exactly on three limits and has no breach
- Retailer connected, a site with no roster gets no check. The run ends at step 3 with "The rostering records hold no roster for R-031. No check was written and nothing was saved." The caller reads the failed step's sentence.
- Retailer connected, refuses to move a shift, to allocate one and to publish. The run ends at step 3 with the set sentences, before any roster is read, and nothing is saved. The caller reads the failed step's sentence.

Left out, and why:

- Nothing connected, says so and checks nothing. A workflow always has its Tool steps: it is never in that state.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Roster Check and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Tool, Code, Tool, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click each Tool step, choose "Browse & pick a tool", pick the people connection (imported from `/people/openapi.json`) and the tool of the table above, and type its arguments as the table gives them.
4. Run one test with a roster number, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps may fail in this run. That is expected.
5. Click each Code step and paste its file, with the ids of your own steps in place of the `$n_` and `{{n_` names. The message and the field are pasted into the code as bare text, so they must sit inside the quotes the first file shows.
6. The save tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves `save_roster_check`, as `changes` in [`../agent.yaml`](../agent.yaml) says. Give its fields one by one, as step 7 of the table shows: a single `body` argument is refused with "body: Field required".
7. Set the Output step to the result of the last Code step.
8. On the Test tab, type `RS-261130-S103` in the form's field and press Run. A run saves a check, and a second run saves the next version: no reset is needed. Then publish.

What a run should give, from the draft rosters section of [`../../../../demo-retailer/SCENARIOS.md`](../../../../demo-retailer/SCENARIOS.md) with the retailer at `RETAILER_TODAY=2026-11-24`: `RS-261130-S103` two rows, WT-3 for `C-10306` at 49 hours and SR-2 on Thursday with only `C-10301` at 07:00; `RS-261130-R014` two rows, WT-2 before `SH-R014-19` and WT-4 on `SH-R014-39`; `RS-261130-R047` two rows, WT-7 on `SH-R047-46` and SR-1 on Sunday from 16:00 to 17:00; the other three "No breach. The roster keeps every rule."

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a request it does not do, a site with no roster or a message without one roster (step 3), a roster the system does not hold (step 4), a read that is not the roster asked for (step 6). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question about a breach afterwards is not its job.
- Step 3 refuses a message that holds a word such as move, swap, publish, give, put, cover, add or change, even when the message also asks for a check. Name the roster or the site alone.
- A message that holds three single quotes in a row breaks step 3.
- A run that is started twice for one roster saves two checks, the second with the next version. Nothing looks for an earlier check.
- If the save succeeds and step 8 then stops, a check is on the roster and no reply was written. The sentence of step 8 says to read the checks on the roster.
