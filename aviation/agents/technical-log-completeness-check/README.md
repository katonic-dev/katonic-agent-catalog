# Technical Log Completeness Check

Checks one day's technical log entries, for the technical records supervisor: each entry against the fields its action needs, with every missing field named.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each morning for the day before, or the technical records supervisor from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the day with every entry checked |
| Changes | Saves a draft technical log completeness check on the day. It certifies nothing |

## What it does

- Reads one day's technical log entries as line maintenance wrote them.
- Checks every entry for a defect description and a certifying signature.
- Checks a rectified entry for the rectification and, where a part was replaced, its part number; a deferred entry for a deferral reference the engineering system holds.
- Names each field missing, and marks an entry whose action is not stated cannot tell.
- Saves the check as a draft and proposes what the technical records supervisor looks at first.

## What it does not do

- Certify an entry, sign for work or write into the technical log.
- Judge a defect or a rectification, or release an aircraft.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the engineering system's fields and sentences.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft technical log completeness check. For the technical records supervisor. Not a certification.", a five-column table (the first column is # and the fifth is called Mark) with one row for each entry, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Technical Log Completeness Check".
- **The form.** One field, "Day (leave empty for the day before)": the day, such as 2027-01-03 or 3 Jan 2027; left empty, the day before the company date.
- **What else starts it.** The clock starts it each morning with the field empty, for the day before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-11-29`: every entry complete; one deferred under a deferral held.
- `2026-11-28`: a signature missing and a part number missing; entries to complete.
- `2026-11-27`: a deferral reference not held and no rectification; entries to complete.
- `2026-11-26`: an entry with no action stated; entries to review.
- `2026-11-01`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The technical records supervisor decides how each entry is completed and reviews an entry whose action is not stated.
