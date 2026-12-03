# Cargo Booking Exception Review

Reviews one cargo booking for exceptions, for the cargo duty manager: its weight, the load on its flight, dangerous goods and documents, from the records the cargo desk keeps.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The cargo duty manager asking for one booking, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the cargo booking with its four checks measured |
| Changes | Saves a draft cargo exception review on the booking. It accepts, refuses and offloads nothing |

## What it does

- Reads one cargo booking: its flight, shipper, consignee, contents, pieces, weight, any dangerous goods declared and the documents on file.
- Gives four rows, always in the same order: the weight of the booking, the load on the flight, the dangerous goods and the documents.
- Takes a load of exactly the aircraft's cargo capacity as within it.
- Marks a check cannot tell when a weight is not recorded.
- Saves the review as a draft and proposes what the cargo duty manager looks at first.

## What it does not do

- Accept, refuse, move or offload a booking.
- Change a booking, a weight or a document.
- Give a view on how dangerous goods are packed or handled.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft cargo exception review. For the cargo duty manager. Not an acceptance or a refusal.", a five-column table (the first column is # and the fifth is called Mark) with one row for each check, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Cargo Booking Exception Review".
- **The form.** One field, "Cargo booking": the cargo booking's id, such as CGB-0000.
- **What else starts it.** Another system can start it by a call with the booking's id, for example when the cargo desk records a booking.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `CGB-4201`: a flight loaded to exactly its capacity; no exception found.
- `CGB-4202`: 3,700 kg against 3,400 kg; a booking exception to resolve.
- `CGB-4203`: batteries for cargo aircraft only on a passenger flight; a booking exception to resolve.
- `CGB-4204`: no air waybill; a booking exception to resolve.
- `CGB-4205`: no weight recorded; a cargo record to complete.
- `CGB-4299`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The cargo duty manager decides whether the booking is accepted, moved, offloaded or refused, and has a missing weight recorded.
