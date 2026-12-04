# Flight Delay Code Review

Reviews one week's delay codes, for the operations control manager: each departure 5 minutes or more late with its codes against the delay and its events, and the week's minutes by cause and by station.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The clock each week for the week before, or the operations control manager from Work Room |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the week with every delay measured |
| Changes | Saves a draft delay code review on the week. It recodes nothing |

## What it does

- Reads one week's late departures with the delay codes operations control recorded and the causes the flight's events show.
- Gives one row for each departure 5 minutes or more late: the delay, the events and the codes, and whether the codes agree.
- Marks a delay with no code, one with the miscellaneous code DC-99, and one whose code names a cause the events do not show or whose coded minutes do not add up to the delay.
- Gives the week's delay minutes by cause and by station.
- Saves the review as a draft and proposes what the operations control manager looks at first.

## What it does not do

- Recode a delay, choose a code or change a delay record.
- Name a cause the events do not record or blame a person, a station or a handler.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft delay code review. For the operations control manager. Not a recoding.", a five-column table (the first column is # and the fifth is called Mark) with one row for each delay, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Flight Delay Code Review".
- **The form.** One field, "Week (leave empty for the week before)": the ISO week, such as 2027-W03; left empty, the week before the company's week.
- **What else starts it.** The clock starts it each Monday with the field empty, for the week before.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `2026-W48`: a delay with no code and one coded DC-99; delays to code.
- `2026-W47`: a weather code on a technical delay and minutes short; delay codes to review.
- `2026-W46`: every delay coded; one exactly 5 minutes late; one of 3 minutes not counted.
- `2026-W40`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The operations control manager decides how each delay is coded, and has a delay with no code or a miscellaneous code coded.
