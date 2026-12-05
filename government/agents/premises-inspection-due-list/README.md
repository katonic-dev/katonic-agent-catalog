# Premises Inspection Due List

For one month, lists the food inspections due: each premises with its risk category, the intervention frequency, the last food inspection and the due date the system works out, and in the authority's month the inspections already overdue and the premises with no risk category, so that the environmental health manager books the visits from one list. It never sets a risk category or books a visit.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The environmental health manager asking for the food inspections due in a month |
| How people meet it | The licensing desk, or Work Room, Automations, with the form |
| Reads from | The authority's licensing system: the month with each food premises listed and its due date worked out, in one read |
| Changes | Saves a draft due list. No category is set and no visit is booked. |

## What it does

- Reads the month as its due list, every time, in one read.
- Writes one row for the month and one for each premises listed, with the system's sentence and standing.
- Gives each premises its category, the intervention frequency, the last food inspection and the due date, and counts a due date on the first or last day of the month as in it.
- In the authority's month, lists the inspections already overdue and the premises with a food inspection but no risk category.
- Where a risk category names another business than the one the registry holds at the premises, shows both and chooses neither.
- Saves the list as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the environmental health manager.

## What it does not do

- Set or change a risk category, book or move a visit, or record an inspection.
- Count a due date of its own or guess a category.
- Say how risky a premises is or which visit should come first.

## What you set up

- No model: the workflow has no model step.
- The authority's licensing system, connected as an imported API, with the 2 operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_inspection_due_list`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Premises Inspection Due List". One field, "Month": the month, as 2026-12 or December 2026.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft food inspection due list. For the environmental health manager. No visit is booked.", a five-column table (the first column is # and the second is called Month or premises) with one row for each part, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences; no model writes it.
- **A month of the inspection plan the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved. The tests that need a second message or an agent with nothing connected are not a workflow's job; the workflow's README names them.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `2026-12`: two inspections due, PRM-1151 on 31 Dec 2026, the last day of the month; the category of PRM-1111 names a closed business, so the records disagree.
- `2026-11`: the authority's month: PRM-1139 is overdue by 112 days and PRM-1130 has a food inspection but no risk category.
- `2027-01`: one inspection due, PRM-1150 on 1 Jan 2027, the first day of the month.
- `2027-02`: no inspection falls due: the table has the month's row alone.
- `2027-06`: the system holds no such month of the inspection plan. The run ends at its read step with the system's own words, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The environmental health manager sets every risk category, settles a business the records disagree on and books every visit. The agent decides nothing and changes nothing.
