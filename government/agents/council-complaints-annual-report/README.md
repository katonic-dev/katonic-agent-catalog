# Council Complaints Annual Report

For one calendar year, prepares the yearly complaints performance and learning report from the complaints register: the complaints received and taken to stage 2, the share answered in time against the target, the outcomes, the complaints by service with a count under 5 not shown, the ombudsman's decisions and the changes services made, so that the complaints manager takes one counted report to the committee. It names no resident and no officer, and publishes nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The complaints manager asking for the yearly complaints report of a year |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's case system: a year of the complaints register with each part of the report counted, in one read |
| Changes | Saves a draft report draft. No complaint is changed and nothing is published. |

## What it does

- Reads the year as its report, every time, in one read.
- Writes one row for each part of the report with the system's sentence and standing: the year, stage 1 and stage 2 answers against the target, outcomes, complaints by service, the ombudsman and changes made.
- Counts only: names no resident and no officer, and leaves a count under 5 by service unshown.
- Where a complaint's answer is dated before it was received, shows both dates, chooses neither and leaves it out of the count.
- For the authority's year, says the counts are not final.
- Saves the report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the complaints manager.

## What it does not do

- Publish or send the report.
- Name a resident or an officer, or count anything of its own.
- Change a complaint or its outcome.

## What you set up

- No model: the workflow has no model step.
- The authority's case system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_complaints_report_draft`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Council Complaints Annual Report". One field, "Year": the calendar year, such as 2025.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft complaints report. For the complaints manager. Counts only. Not published.", a five-column table (the first column is # and the second is called Part of the report) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A year of the complaints register the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `2025`: a whole year: stage 1 answers at 82% and stage 2 at 67%, under the target of 90%; Environment has fewer than five complaints and its count is not shown.
- `2024`: CPL-7104 is answered on 11 Oct 2024, three days before it was received: the records disagree, and it is left out of the stage 1 count.
- `2023`: CPL-7014 and CPL-7015 were closed with no outcome recorded.
- `2026`: the authority's year: the counts to 30 Nov 2026 are not final; Environment's count of exactly 5 is shown.
- `2019`: the system holds no such year of the complaints register. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The complaints manager settles any dates that disagree, has each missing outcome recorded, checks the report and takes it to the committee. The agent decides nothing and changes nothing.
