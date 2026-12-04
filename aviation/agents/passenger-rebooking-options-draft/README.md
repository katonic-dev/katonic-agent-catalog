# Passenger Rebooking Options Draft

Drafts the rebooking options for one cancelled flight, for the rebooking supervisor: each waiting booking on the earliest later flight of the route within 24 hours with seats for the whole party.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The rebooking supervisor asking for one cancelled flight, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's passenger system: one read of the flight with every waiting booking placed |
| Changes | Saves a draft of rebooking options on the flight. It rebooks nothing |

## What it does

- Reads one cancelled flight's bookings waiting for a new seat, and the later flights of the same route within 24 hours with their seats free.
- Places each booking, in booking order, on the earliest of them with the seats for the whole party; the seats one booking takes are not there for the next.
- Keeps a flight exactly 24 hours after the cancelled one within the window.
- Marks a booking with no such flight no seat in 24 hours, and a booking that would come to a flight whose seats are not counted cannot tell, with every booking after it.
- Saves the draft and proposes what the rebooking supervisor looks at first.

## What it does not do

- Rebook a passenger, hold a seat or change a booking.
- Split a party, or look at another route or carrier.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the passenger system's fields and sentences.
- The company's passenger system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft rebooking options. For the rebooking supervisor. Not a rebooking.", a five-column table (the first column is # and the fifth is called Mark) with one row for each booking waiting for a new seat, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Passenger Rebooking Options Draft".
- **The form.** One field, "Cancelled flight": the cancelled flight's id, such as LEG-0000.
- **What else starts it.** Another system can start it by a call with the flight's id, for example when operations control cancels a flight.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `LEG-4151`: three parties placed, one exactly 24 hours later, one with no seat; bookings with no seat to resolve.
- `LEG-4152`: the later flight's seats not counted; seat counts to complete.
- `LEG-4153`: every party seated on the next morning's flight; a seat for every booking.
- `LEG-4199`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The rebooking supervisor decides each rebooking and has the seats on a later flight counted.
