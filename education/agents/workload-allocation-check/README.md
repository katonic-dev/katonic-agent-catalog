# Staff Workload Allocation Check

Checks one team's draft workload allocation for the year against the workload model, one row for each member of staff, so that the head of school sees at once every load above 110% or below 90% of the contracted hours, every teaching and research contract with less than 20% for research, every allocation with hours still to be confirmed and every contract the model does not cover, each with the sentence of the university's timetabling system and every total and share. It moves no hours and changes no contract.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The school office, when a draft allocation for the year is ready, or a head of school |
| How people meet it | Work Room, Automations, with the form; the head of school reads the result |
| Reads from | The university's timetabling system: the allocation as held, with each member's contract and hours by activity, and the system's measure of each member, in one read |
| Changes | Saves a draft workload allocation check. The allocation is unchanged; no hours are moved and no contract is changed. |

## What it does

- Reads the allocation, every time. One read gives the allocation as held (the team, the year, each member's contract, fraction of full time and hours by activity) and what the system worked out: one standing and one sentence for each member of staff.
- Writes one row for each member, in the allocation's order, with the system's sentence and its standing as the mark: within, over, under, research short, cannot tell or rules silent. It adds up no hours of its own.
- Counts exactly 90% and exactly 110% as within the range, and exactly 20% research as keeping to the model, as the system measures it.
- Marks a contract the model says nothing of, such as a visiting fellow's, as rules silent, and hours still to be confirmed as cannot tell.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the head of school, or the school manager where hours are to complete.

## What it does not do

- Move hours, change an allocation or a contract, or agree an allocation.
- Fill in hours that are still to be confirmed.
- Decide a load for a contract the model says nothing of.
- Add up or work out hours or a share of its own, or judge anyone's work.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the timetabling system's fields and sentences.
- The university's timetabling system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft workload allocation check. For the head of school. Not issued.", a five-column table (#, Member of staff, What the allocation shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Staff Workload Allocation Check".
- **The form.** One field, "Workload allocation": the allocation's id.
- **What else starts it.** A call. The school office calls the workflow's API with the allocation's id when a draft allocation is ready. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `WLD-6001`: Three members within the range, STF-429 at exactly 110.0%. Proposal: for the head of school, every load within the range.
- `WLD-6002`: STF-422 at 112.1%, above 110%: over. Proposal: for the head of school, loads outside the range.
- `WLD-6003`: STF-431 at 84.8%, below 90%: under; STF-433 with 15.2% research: research short. Proposal: for the head of school, loads outside the range.
- `WLD-6004`: STF-434, a visiting fellow, a contract the model says nothing of: rules silent. Proposal: for the head of school, the workload model does not cover it.
- `WLD-6005`: STF-437 with administration hours to be confirmed: cannot tell. Proposal: for the school manager, allocations to complete.
- `WLD-6099`: the system holds no such allocation. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The head of school decides every allocation and every load outside the range, and decides for a contract the model says nothing of. The school manager completes hours still to be confirmed. The agent decides nothing, moves no hours and writes to no one.
