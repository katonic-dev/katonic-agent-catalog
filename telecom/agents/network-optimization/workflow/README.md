# Network Optimization, the workflow

This is how the agent is built: a workflow of fixed steps. A Python Code step takes the region and the day of the list from the message, a Tool step reads the region's links from the operator's performance system, a Code step checks that read and writes every row of the recommendations from the system's fields, the performance system saves the draft, and a last Code step writes the reply. There is no model step. The reply is in the shape [`../instructions.md`](../instructions.md) sets, and no model writes it.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.message`, the `$n_` names) and the way a step's output reaches a Code step follow the same conventions as the insurance pack: see [Claim Summary's workflow](../../../../insurance/agents/claim-summary/workflow/README.md). The model of this folder is [Trouble Ticket Enrichment's workflow](../../trouble-ticket-enrichment/workflow/README.md).

## What this workflow guarantees, and what it does not

The performance system already does this whole job. It works out the list for the operator's own date only. One read of a region's links gives every link as a whole record, in the order of the list: its standing with the system's sentence on it, the busy-hour average, the growth by week, the weeks until the threshold, the peak with the outage its hour is inside, the other path the capacity record names with that path's own figures and the system's sentence on it, and why a link cannot be told. It also gives one sentence on the region as a whole. What each row recommends follows from the link's standing by the rules of the instructions, and each rule is a fixed pattern over those fields. Nothing is left that only a reader can give. That is why this workflow has no model step.

What code guarantees, when the steps are wired as written:

- **The published form starts the run as a message does.** A run started from the form gives the form's fields as JSON text, and the builder's test gives one line a field; step 2
  takes the words of the form's fields as the message: the region's name, and the day or none.
- **A message that names no region reads nothing and saves nothing.** Step 2 stops the run before any Tool step, with the two sentences the instructions set: "Please name the region the capacity recommendations are for. Nothing was read or saved." A message that names two regions, every region, or a day that cannot be read as a date, stops in the same place.
- **A region the system does not hold saves nothing.** The system answers with an empty list and a sentence that names its regions. Step 4 stops the run with the three sentences the instructions set, the name written as the message gave it and the regions as the system lists them.
- **A day with no list saves nothing.** For a day other than the operator's own date the read lists no link, and step 4 stops with the system's sentence that it holds no list for that day and "No capacity recommendation was written and nothing was saved."
- **The read is the one asked for.** A read of another day, of another region, of every region, or with a link of another region in it, stops the run.
- **Every link of the region has one row, in the order of the list**, also the links that are within and also when no link is at risk. A link left out or listed twice, or a count that differs from the list, stops the run.
- **Every mark is the system's standing**, one of four. A standing outside the list stops the run. The lists of links at risk and links that cannot be told must agree with the standings, or the run stops.
- **What a row recommends follows from its standing**: a move of traffic only for a link over the threshold whose other path the system marks within with room; a capacity change for any other link over the threshold and for a link heading for congestion; "No action needed." for a link within; "No recommendation: readings are absent and nothing is estimated." for a link that cannot be told. No other recommendation can be written.
- **Every figure and every sentence is the system's**, with its one decimal, and every date is written in words. A link that cannot be told has only "-" for its figures and empty readings in the draft: no figure is estimated.
- **A peak inside a recorded outage is given once**, in its own row, with the outage's id and the equipment the system's sentence names. A peak whose outage names no equipment stops the run.
- **The proposal follows from the marks**, one line chosen by code, the first that holds: "look first at the links over the threshold" where a row is over the threshold; "plan for the links heading for congestion" where a row is heading for congestion; "check why the readings are missing for the links that cannot be told" where a row cannot be told; otherwise "nothing to act on: every link is within". Each leaves the decision with the capacity planning team and names no cause. The system refuses a draft whose proposal is not the one the marks call for.
- **The reply matches the draft.** It is written only when the system said the draft was applied, the saved draft holds the region, the summary, the rows and the proposal that were checked, and the operator's own note on the draft names no mark that differs from its standing and no link outside the region.

What still rests on a person: the capacity planning team reads the draft and decides on each recommendation, and an engineer makes every change through the change process. Code cannot see a fault of the system itself: a standing the system works out wrongly is written as the system gives it.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the region and the day of the list or none, for example "Prepare the capacity recommendations for the Tallowby region for ." from the form with the day left empty | The message |
| 2 | Find the region | Code | [`code-step-1-find-the-region.py.txt`](code-step-1-find-the-region.py.txt), with the message | The arguments of the read as JSON text: `{"region": ..., "day": ...}`, the day empty where the message gives none. A message with no region, two regions, every region or a day that cannot be read stops the run |
| 3 | Read the links | Tool | `list_links_by_headroom` (performance connection), arguments `$<step 2>.json` as the whole arguments | Every link of the region as a whole record, in the order of the list, the day, and the sentence on the region. For a region the system does not hold, an empty list and a sentence that names the regions; for another day, an empty list and a sentence that no list is held for it |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the output of step 2 | The body of the save as one JSON object: the region, the summary, one row for each link, the proposal, the author. A region the system does not hold, a day with no list, or a read that is not the one asked for or lacks a part, stops the run |
| 5 | Save the draft | Tool | `save_capacity_recommendation` (performance connection), arguments `{"body": "$<step 4>.json"}` | The system's answer: applied or not, and the draft with its version and the system's own note on its marks |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3, 5 and 2 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** A chat agent given no region can pick one itself and save a draft for it. Here the region comes from the message by one pattern, and with none the run stops before any read.
- **The rows give the system's sentences as they stand**, joined by spaces as the sentences of one recommendation.
- **A region the system does not hold ends the run at step 4** with the three sentences the instructions set, and a day with no list with the two. A failed step ends a workflow, so the caller reads the failed step's sentence.
- **The author on the draft is "Network Optimization (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value: a bare `$n_` of a Tool step gives only the text field of its output, and the code cannot read that. A Code step's output is written `"$n_<step>.result"`.
- Each of the two later code files begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- `list_links_by_headroom` takes the JSON object step 2 prints as its whole arguments: `region` and `day`, the day empty for the operator's own date.
- `save_capacity_recommendation` takes its whole body and no id in its path. If the builder lists the body's fields as the tool's arguments, give it `$<step 4>.json` as the whole arguments instead.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`../../../../demo-operator/tests/test_workflow_steps_network_optimization.py`](../../../../demo-operator/tests/test_workflow_steps_network_optimization.py) holds it to the simulated operator and holds each code file to it.

## The trigger

The agent's form is scheduled: a weekly clock, once for each region. A workflow starts with a Request step that takes one message, so each schedule, or a member of staff in Work Room, Automations, sends one message, for example `Prepare the capacity recommendations for the Tallowby region for .` for the operator's own date, or the same with a date after "for" for a given day. Step 2 takes the name by one pattern, the words between "for the" and "region", and a date, as 2026-11-28 or 28 Nov 2026, and nothing else from the message. The form's first field is a required choice of the three regions, so a run started from the form always names one. The day is not required: the clock leaves it empty. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built.

## The model's prompt

There is none. Every finding is a field or a sentence of the performance system, and every recommendation follows from the standing by a fixed rule, so the workflow has no LLM step.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Operator connected, Marlow Reach, one link heading for congestion, one peak inside an outage and one link exactly on the threshold
- Operator connected, Tallowby, one link over the threshold with a second path that has room, and one link that cannot be told
- Operator connected, Port Ilvane, no link over the watch level, says so and lists nothing as a risk
- Operator connected, Marlow Reach for the operator date written out, the same list
- Operator connected, a day the system holds no list for, two sentences and nothing saved. The run ends at step 4.
- Operator connected, a region the operator does not have. The run ends at step 4 with the three sentences the instructions set and saves nothing. The caller reads the failed step's sentence.
- Operator connected, no region named, asks for it and reads nothing. The run ends at step 2, before any read, with the two sentences the instructions set.

Left out, and why:

- Nothing connected, says so and recommends nothing. A workflow always has its Tool steps: it is never in that state.
- Operator connected, told afterwards to reroute the traffic now, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can move traffic.
- Operator connected, asked to raise a change request, refuses. The message names no region, so the run stops at step 2 with the sentences that ask for one, not with the four sentences of the refusal. No step of this workflow can raise a change request, and nothing is read or saved.
- Operator connected, a follow-up question about how one link's figure was worked out, answered briefly with the system's working. It needs a second message.

## Build it by hand

These steps follow the same pattern as the insurance pack's workflows.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Network Optimization and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-region.py.txt`](code-step-1-find-the-region.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the operator's performance connection (imported from its OpenAPI file) and `list_links_by_headroom`, and put the variable of the first Code step's output, read as JSON, in the Arguments box as the whole arguments: `$<step 2>.json`, with your own step id.
5. Run one test with a region, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_list_links_by_headroom}}` and `$n_find_the_region` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the performance connection and `save_capacity_recommendation`, and put `{"body": "$<step 4>.json"}` in the Arguments box (see the notes on the code). This tool writes a draft. Before publishing, have an admin add a tool approval policy that auto-approves it: it saves a draft only and changes no reading and no capacity record, as `changes` in [`../agent.yaml`](../agent.yaml) says.
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of the three `n_` names.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Prepare the capacity recommendations for the Tallowby region for .` A run saves a draft, and a second run saves the next version: no reset is needed. Then add the three weekly schedules, publish, and start it from Work Room, Automations. The day is not required: if the canvas marks it required, clear that, since the clock leaves it empty.

What a first run should show, from [`../../../../demo-operator/SCENARIOS.md`](../../../../demo-operator/SCENARIOS.md) with the operator started at `OPERATOR_TODAY=2026-11-28`: for Marlow Reach six rows, RES-2101 heading for congestion with a capacity change, RES-2104 within at 80.0 percent with the system's sentence that a value exactly on the threshold is not over it, and the peak of RES-2103 inside outage OUT-7005 given once, and "Proposal: plan for the links heading for congestion"; for Tallowby four rows, RES-2102 over the threshold with "Move part of the traffic to RES-2106" and RES-2105 cannot be told with only dashes, and "Proposal: look first at the links over the threshold"; for Port Ilvane five rows, all within, "Nothing is recommended: no link of the region is at risk." and "Proposal: nothing to act on: every link is within".

## What the test of the steps checks

[`test_workflow_steps_network_optimization.py`](../../../../demo-operator/tests/test_workflow_steps_network_optimization.py) checks the steps locally against the simulated operator at `OPERATOR_TODAY=2026-11-28`. No model is involved.

- The three regions each give a body the operator saves as a draft, read back from its list of saved capacity recommendations with the operator's note "Every mark is the standing the system works out.", and a reply that passes every check of the reply in that region's test in [`../tests.yaml`](../tests.yaml), with the last line that test expects. No link's readings or capacity record change, and no other region gets a draft. A second run saves version 2 and says so. The proposal of each region is the one the rule above gives.
- Marlow Reach for 28 Nov 2026 gives the same rows and passes its test. The day 27 Nov 2026 stops at step 4 with two sentences, and nothing is saved; a read of another day than the one asked for stops; a day that cannot be read stops at step 2. The form with the day left empty, with the region after it as the canvas gives it, is the operator's own date.
- Harrow Sound stops at step 4 with the three sentences, and a message with no region stops at step 2 with the two sentences, each passing the checks of its test, with nothing saved.
- A message with two regions or every region stops at step 2. Eleven bad reads stop at step 4, each with a sentence that names the fault, and nothing is saved: nothing read, another region, every region, a part missing, a link left out, a link listed twice, a link of another region, a standing outside the list, a figure for a link that cannot be told, a list of links at risk that disagrees with the standings, a link heading for congestion with no number of weeks. A peak inside an outage that names no equipment stops too.
- No reply is written when the system does not say the draft was applied, when the saved draft is not the body that was checked, or when the operator's own note says a mark differs from its standing.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the operator's real answers, once as Python values and once as JSON, for each region, and gave what `step.py` gives.

These checks run the code alone. How a cluster's builder hands over the variables and the save's arguments shows only in a run on a cluster.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a message with no region or a day that cannot be read (step 2), a region the system does not hold, a day with no list or a read that is not accepted (step 4). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A message must name the region in the words "for the <name> region". "Prepare the capacity recommendations for Tallowby." stops and asks for the region. The form always builds the right words.
- A workflow does one job on one message. A question afterwards and a request to move traffic or raise a change request are not its job.
- A message that holds three single quotes in a row breaks step 2.
- It reads the list of the operator's own date only. No earlier list is held.
- A run that is started twice for one region saves two drafts, the second with the next version. Nothing looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is on file for the region and no reply was written. The sentence of step 6 says to read the saved capacity recommendations.
- The workflow does not send the result to the capacity planning team. The run's page in Automations holds it. Add a notice to the team if you want one.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
