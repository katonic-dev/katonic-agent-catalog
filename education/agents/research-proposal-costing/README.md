# Research Proposal Costing Check

Reads a grant proposal's budget lines against the costing rules, so that the research office sees before submission which lines are not costed to the rules: each staff line against the member of staff's hourly rate and hours, the indirect costs against the overhead rate, and each cost against what the funder allows, with the amount entered, the amount the rules give and the difference, and the sentence of the university's finance system. It never submits the proposal.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The research office, before a proposal is submitted |
| How people meet it | Work Room, Automations, with the form; the research office reads the result |
| Reads from | The university's finance system: the grant proposal as held, the staff rates, the overhead rate and the system's measure of each line, in one read |
| Changes | Saves a draft proposal costing check. The proposal is unchanged; no line is changed and nothing is submitted. |

## What it does

- Reads the grant proposal, every time. One read gives the proposal as held (the funder, the principal investigator and the budget lines) and what the system worked out: one standing and one sentence for each line.
- Writes one row for each budget line, in the proposal's order, with the system's sentence and its standing as the mark.
- Gives each difference to the cent, as the system does.
- Marks a line that rests on a staff rate not held as cannot tell.
- Saves the proposal costing check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the research office.

## What it does not do

- Submit the proposal, or change a line.
- Work out an amount itself, or set a rate.
- Judge the research.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the finance system's fields and sentences.
- The university's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft proposal costing check. For the research office. Not submitted.", a five-column table (#, Line, What the finance system shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Research Proposal Costing Check".
- **The form.** One field, "Grant proposal": the grant proposal's id.
- **What else starts it.** A call. The research office calls the workflow's API with the proposal's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `RPP-7701`: A staff line, consumables and indirect costs, each costed to the rules. Proposal: for the research office, every line costed to the rules.
- `RPP-7702`: A staff line costed at the wrong rate, and the indirect costs that rest on it. Proposal: for the research office, lines to correct.
- `RPP-7703`: A workshop dinner the funder does not allow. Proposal: for the research office, costs the funder does not allow.
- `RPP-7704`: A research assistant post with no member of staff named: cannot tell, nor the indirect costs. Proposal: for the research office, rates to confirm.
- `RPP-7705`: Amounts that round to the cent, each matching. Proposal: for the research office, every line costed to the rules.
- `RPP-7799`: the system holds no such grant proposal. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The research office decides how each line is corrected and whether the proposal is submitted, and confirms any staff rate not held. The agent decides nothing and writes to no one.
