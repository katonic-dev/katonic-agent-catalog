# Annual Programme Monitoring Pack

Prepares a programme's yearly monitoring pack from the records system, so that the programme leader starts the commentary from the figures rather than from gathering them: the students enrolled by year, the progression with its rate, the final-year awards by class, the themes of the course evaluations and the actions agreed the year before, each counted with the sentence of the university's records system. Every count under 5 is given as fewer than 5, and no student or member of staff is named.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The quality office, once a year for each programme |
| How people meet it | Work Room, Automations, with the form; the programme leader reads the result |
| Reads from | The university's records system: the monitoring review as held, with the register's counts, the evaluation themes and the earlier actions, and the system's measure of each section, in one read |
| Changes | Saves a draft programme monitoring pack. The programme is unchanged; the pack gives counts only and the commentary is the programme leader's. |

## What it does

- Reads the monitoring review, every time. One read gives the review as held (the programme, the year and its counts) and what the system worked out: one standing and one sentence for each section.
- Writes one row for each section, PMR-1 to PMR-5 in order, with the system's sentence and its standing as the mark.
- Gives every count as the system does, with each count from 1 to 4 as fewer than 5.
- Names each earlier action still open, and each section with no data.
- Saves the programme monitoring pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the programme leader.

## What it does not do

- Write the commentary or the actions for the coming year.
- Name a student or a member of staff, or give a count under 5.
- Judge the programme, or change it.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft annual programme monitoring pack. For the programme leader. Counts only.", a five-column table (#, Section, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Annual Programme Monitoring Pack".
- **The form.** One field, "Monitoring review": the monitoring review's id.
- **What else starts it.** A call. The quality office calls the workflow's API with the monitoring review's id. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `APM-7401`: Counts of exactly 5 given as they are; every action done. Proposal: for the programme leader, the pack ready for commentary.
- `APM-7402`: A count of withdrawals under 5, hidden with the rate; one action still open. Proposal: for the programme leader, actions still open.
- `APM-7403`: No evaluation themes held: no data; a class of award under 5. Proposal: for the programme leader, data to confirm.
- `APM-7404`: A programme yet to have a final year: no awards; two actions open. Proposal: for the programme leader, data to confirm.
- `APM-7405`: Counts of 5 and of 0 are given as they are. Proposal: for the programme leader, the pack ready for commentary.
- `APM-7499`: the system holds no such monitoring review. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The programme leader writes the commentary and the actions for the coming year, and has the quality office confirm any section with no data. The agent decides nothing and writes to no one.
