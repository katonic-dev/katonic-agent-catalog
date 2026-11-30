# Inspection Report Review

For an inspection report of a food or building inspection, sets out each finding with what the report shows, the inspection standard item it falls under and the item's severity, the earlier findings of the same item at the same premises, and the one follow-up the authority's licensing system works out from the follow-up table, so that the environmental health manager or the building control officer sees at once what each finding asks for. It serves no notice, sends no letter and books no visit.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day at 07:00, once for each report filed the working day before, or a member of the licensing team |
| How people meet it | An inspection report: the Licensing desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's licensing system: the report with each finding as filed, the probe log or photo record, the standard item, its severity, the earlier findings of the same item at the premises and the follow-up for each finding, in one read |
| Changes | Saves a draft follow-up. The draft serves no notice, sends no letter, books no visit and leaves the report as it was |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the report, every time. One read gives the report as filed (the premises, the business, the inspector, the kind, the dates and each finding with the inspector's note, any reading, the probe log or photo record and whether it was put right) and what the system worked out for each finding: the standard item and its severity, the earlier findings of the same item at the premises with their dates, the first day of the repeat window, whether it is a repeat, and the follow-up with the last date of a re-inspection.
- Writes one row for each finding, with the system's sentence and its follow-up: no action, advice letter, re-inspection by a date, for the manager to consider a notice, standard silent or records disagree. It judges no finding again.
- Shows an earlier finding one day before the window of 24 months, which makes no repeat, and a reading exactly on its limit, which meets the item.
- Where the inspector's note and the probe log give different readings, shows both and chooses neither, and applies no severity.
- Where no item of the inspection standard covers a finding, says so and proposes no follow-up for it.
- Addresses a food report to the environmental health manager and a building report to the building control officer.
- Saves the follow-ups as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every finding has a follow-up, or a finding to settle first.

## What it does not do

- Serve or draft a notice, send a letter, or book or move a visit.
- Change the report or close a finding.
- Count a repeat window or a working day of its own, or file a finding under an item the system does not give.
- Name a cause for a finding beyond what the report records.
- Guarantee the same words on every run. The follow-up is a draft for the manager. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's licensing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The report's read already gives each item's words and severity, the earlier findings and the follow-up, so the agent does not read the inspection standard apart. The agent does not list the reports either: the clock's run does, and starts one run for each.
- The Licensing desk, which sends the report's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

The workflow has no model step: the licensing system's read of an inspection report gives every finding's standard item, severity, earlier findings, repeat, follow-up and sentence, and code writes the reply. A report the system does not hold ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

- **Where staff start it.** In Work Room, Automations, as "Inspection Report Review", with one field, "Inspection report": the report's id.
- **What else starts it.** A clock, each working day at 07:00. The licensing system's list of reports read with no date gives the reports filed on the working day before, and the clock starts one run for each with the report's id. On the invented authority on 30 Nov 2026 that day is Friday 27 Nov 2026, and the runs are `INR-5401`, `INR-5402` and `INR-5403`. Whether the platform's schedule can start one run for each listed report is to be checked on a cluster.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. Before the first publish, add an "Auto-approve" row for `save_inspection_follow_up` in Studio, Tool approval policies.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `INR-5401`: a food inspection of Ferry Row Greens. The deli cabinet at 11.2 degrees repeats a finding of 3 Mar 2025: for the environmental health manager to consider a notice. The inspector's note and the probe log disagree on the hot display (58.0 and 66.0), and no item covers the unlabelled chilli oil. Proposal: a finding to settle first.
- `INR-5402`: a building inspection of Kiln Quarter Print Works. A blocked fire exit: re-inspection by 11 Dec 2026. Emergency lighting, a repeat: re-inspection by 18 Dec 2026. A loose handrail whose earlier finding is one day before the window: advice letter. Proposal: every finding has a follow-up.
- `INR-5403`: a food inspection of Northgate Canteen. Mouse droppings, a critical finding: for the environmental health manager to consider a notice. A chiller reading of 8.0 degrees, exactly on the limit: no action.
- `INR-5499`: the system holds no such report. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The environmental health manager decides on the follow-ups of a food report and the building control officer on those of a building report: only they consider and serve a notice, send a letter or book a visit, and they settle a finding the standard does not cover or whose records disagree. The agent decides nothing and changes nothing.
