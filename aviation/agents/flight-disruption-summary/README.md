# Flight Disruption Summary

Summarises one flight that did not run as planned, for the duty manager at operations control: what happened to the flight, and where each group of its passengers stands.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | A duty manager asking for the summary of one flight, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the flight with its passengers grouped and measured |
| Changes | Saves a draft disruption summary on the flight. It rebooks no one and changes no flight or booking |

## What it does

- Reads the flight as operations control recorded it: its status (cancelled, delayed or diverted), its times, the cause category and its events.
- Gives one row for each group of passengers: those ending their journey at the destination, then those connecting to each onward flight.
- For a cancelled or diverted flight, says of each group how many passengers hold a confirmed seat on a new flight, booking by booking.
- For a delayed flight, says of each connecting group whether the connection holds against the minimum connection time at the home base. Exactly the minimum holds.
- Saves the summary as a draft and proposes what the duty manager looks at first.

## What it does not do

- Rebook, protect or offload a passenger, or change a flight.
- Offer care, hotels or meals, or decide on compensation.
- Name a cause the records do not show, or judge the crew, the station or anyone else.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft disruption summary. For the duty manager. Not issued.", a five-column table (the first column is # and the fifth is called Mark) with one row for each group of passengers, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Flight Disruption Summary".
- **The form.** One field, "Flight": the flight's id, such as LEG-0000.
- **What else starts it.** Another system can start it by a call with the flight's id, for example when operations control closes a disruption.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `LEG-4101`: cancelled, both groups rebooked; every passenger accounted for.
- `LEG-4102`: delayed 190 minutes; one connection missed and partly rebooked, one held at exactly the minimum; passengers still to rebook.
- `LEG-4103`: diverted; the terminating group not rebooked; passengers still to rebook.
- `LEG-4104`: cancelled; a rebooking onto a flight the system does not hold, cannot tell; a rebooking record to check.
- `LEG-4105`: delayed 25 minutes; the connection holds; every passenger accounted for.
- `LEG-4199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

Everywhere that matters. The duty manager decides on further rebooking, care and compensation. A group marked cannot tell has a rebooking onto a flight the operations system does not hold, and the duty manager has the record checked.
