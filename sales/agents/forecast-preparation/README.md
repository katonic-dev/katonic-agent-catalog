# Forecast Preparation

Each Friday, once for each account owner, or for one owner when a member of the sales team asks, sets out the owner's forecast for the quarter running, so that the sales director starts from a complete picture: the quota, what is closed won, the commit with the stage of each committed deal, the best case and the pipeline, the forecast (closed won plus commit) and the gap to the quota, and the owner's call against the forecast, each with the company sales system's sentence. A call more than 10.0% above or below the forecast differs; exactly 10.0% stands. A call submitted by someone other than the owner is named as a control point, as the records that hold it, accusing no one. Where the quota record and the quota letter differ, or a committed deal runs over several years, both figures stand. It submits and changes no call and no deal.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Friday at 15:00, once for each account owner, for the quarter running, or a member of the sales team, for one owner |
| How people meet it | The [Pipeline desk](../../desks/pipeline/README.md), for the sales director. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the quota record and any quota letter, every opportunity of the owner closing in the quarter with its stage, amount and forecast category, the owner's latest call with who submitted it, and the system's measure of each figure, in one read |
| Changes | Saves a draft forecast, kept as FCS-<owner>-<quarter>. The draft submits no call and leaves every deal as it was |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the forecast, every time. One read gives the forecast's id, the owner and the quarter with its dates, then what the system worked out: the quota by each record, closed won, the forecast each way, and one row for each of the seven figures and checks with a rule, a standing and the system's sentence.
- Writes the seven rows in their order, with the system's sentence and its standing as the mark: given, met, not met, stands, differs, control point, disagree or rules silent. It judges no row again and adds up nothing.
- Marks a call exactly 10.0% above or below the forecast as standing, with the system's sentence that says so.
- Where the quota record and the quota letter give a different quota, gives each quota and the gap each way and chooses neither.
- Where a committed deal runs over several years, gives the commit, the forecast and the call with the whole value and with the first year, and marks those rows rules silent.
- Names a call submitted by someone other than the owner in the call's row, marked control point, and names no motive.
- Saves the forecast as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the call stands on the records; back to the owner, the call differs from the records; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Submit a forecast, change an owner's call, or change a deal's amount, stage or forecast category.
- Prepare a forecast for a quarter other than the one running: the system refuses it, and the agent gives the system's sentence.
- Say that a quota will be met or missed, or that a deal will close.
- Add up, take away or work out a share of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive the records do not show.
- Guarantee the same words on every run. The forecast is a draft for the sales director. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's sales system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The forecast read already gives the owner from the register, the quota and the quota letter, every opportunity closing in the quarter and the call, so the agent reads none of them apart.
- The Pipeline desk, which sends the owner's employee id and the quarter, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the two tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_forecast_preparation` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft forecast. For the sales director. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Figure or check cell is never a dash) with the seven rows, and a last line that starts "Proposal:".
6. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Forecast Preparation".
- **The form.** Two fields, "Account owner (employee id)" and "Quarter or today".
- **What a run does.** It takes the message "Prepare the forecast of" with the owner's employee id, "for" and the quarter or today. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, each Friday at 15:00, one schedule for each of the five account owners, each carrying its owner and the word today. On the invented company, whose date is pinned at 30 November 2026, the quarter running is 2026-Q4.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the sales director.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `EMP-3040` for `2026-Q4` (or for `today`): forecast USD 108,000.00, gap USD 42,000.00; the call USD 118,800.00 is 10.0% above, exactly the limit, which stands. Proposal: the call stands on the records.
- `EMP-3041` for `2026-Q4`: OPP-1502 is in commit at propose, not met; forecast USD 66,742.00; the call 19.9% above, differs. Proposal: back to the owner.
- `EMP-3351` for `2026-Q4`: the call was submitted by Wilhelmina Corrow (EMP-3350), not the owner: a control point. Proposal: a control point first.
- `EMP-3352` for `2026-Q4`: the quota record gives USD 140,000.00 and the quota letter USD 160,000.00; the gap USD 16,745.00 by the record and USD 36,745.00 by the letter. Proposal: the records disagree.
- `EMP-3353` for `2026-Q4`: OPP-1551 runs over three years; the forecast is USD 140,336.00 with the whole value and USD 82,736.00 with the first year, and the call differs one way and stands the other. Proposal: the rules do not cover it.
- `EMP-3399` for `2026-Q4`: the register holds no such owner. Two sentences, and nothing is saved. `EMP-3040` for `2027-Q1`: the system's sentence that a forecast is prepared for the quarter running, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales director decides the team's forecast and submits it, settles a quota the records give two ways, and decides how a deal over several years counts where the rules are silent. The owner submits the owner's own call. The agent decides nothing, judges no one and changes nothing.
