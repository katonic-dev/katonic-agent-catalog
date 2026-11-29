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

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_inspection_follow_up` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft inspection follow-up. For the environmental health manager. Not issued." for a food report or "Draft inspection follow-up. For the building control officer. Not issued." for a building report, a six-column table (the first column is # and the sixth is called Proposed follow-up) with one row for each finding, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Inspection Report Review (automation)".
- **The form.** One field, "Inspection report": the report's id.
- **What a run does.** One work step hands the agent the message "Review inspection report" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each working day at 07:00. The licensing system's list of reports read with no date gives the reports filed on the working day before, and the clock starts one run for each with the report's id. On the invented authority on 30 Nov 2026 that day is Friday 27 Nov 2026, and the runs are `INR-5401`, `INR-5402` and `INR-5403`. Whether the platform's schedule can start one run for each listed report is to be checked on a cluster.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the clock.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `INR-5401`: a food inspection of Ferry Row Greens. The deli cabinet at 11.2 degrees repeats a finding of 3 Mar 2025: for the environmental health manager to consider a notice. The inspector's note and the probe log disagree on the hot display (58.0 and 66.0), and no item covers the unlabelled chilli oil. Proposal: a finding to settle first.
- `INR-5402`: a building inspection of Kiln Quarter Print Works. A blocked fire exit: re-inspection by 11 Dec 2026. Emergency lighting, a repeat: re-inspection by 18 Dec 2026. A loose handrail whose earlier finding is one day before the window: advice letter. Proposal: every finding has a follow-up.
- `INR-5403`: a food inspection of Northgate Canteen. Mouse droppings, a critical finding: for the environmental health manager to consider a notice. A chiller reading of 8.0 degrees, exactly on the limit: no action.
- `INR-5499`: the system holds no such report. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The environmental health manager decides on the follow-ups of a food report and the building control officer on those of a building report: only they consider and serve a notice, send a letter or book a visit, and they settle a finding the standard does not cover or whose records disagree. The agent decides nothing and changes nothing.
