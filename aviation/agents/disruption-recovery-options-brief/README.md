# Disruption Recovery Options Brief

Lays out the recovery options for one disrupted flight, for the operations control manager: delay, swap or cancel and rebook, each measured against curfews, crew duty, seats and hold.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The operations control manager asking for one disrupted flight, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the flight with every option measured |
| Changes | Saves a draft recovery options brief on the flight. It chooses nothing |

## What it does

- Reads one disrupted flight with what went wrong and what is booked.
- Times a delay from when the flight's own aircraft is back, and a swap from when the spare is free, each 30 minutes after the aircraft is ready.
- Measures each against the curfews at both ends and the end of the crew's duty, and a swap against the spare's seats and hold.
- Measures cancel and rebook against the seats free on the later flights, and marks an option that rests on a figure not recorded cannot tell.
- Saves the brief as a draft and proposes what the operations control manager looks at first.

## What it does not do

- Choose an option, move, delay or cancel a flight, or swap an aircraft.
- Rank the options or rebook a passenger.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft recovery options brief. For the operations control manager. Not a decision on the flight.", a five-column table (the first column is # and the fifth is called Mark) with one row for each recovery option, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Disruption Recovery Options Brief".
- **The form.** One field, "Flight": the flight's id, such as LEG-0000.
- **What else starts it.** Another system can start it by a call with the flight's id, for example when operations control opens a recovery case.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `LEG-4141`: the delay and the swap both possible; options to choose from.
- `LEG-4142`: crew out of hours, a spare too small, seats not counted; figures to complete.
- `LEG-4143`: no estimate for the aircraft, exactly enough seats later; options to choose from.
- `LEG-4145`: every option ruled out, the delay by the curfew; no option possible.
- `LEG-4199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The operations control manager chooses the recovery and has a figure not recorded found.
