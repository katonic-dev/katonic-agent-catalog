# Airworthiness Directive Applicability Pack

Sets one new airworthiness directive beside the parts installed on the fleet, for the engineer: each part of a part number the directive names, marked applies, does not apply or cannot tell from its serial and its modifications, with the date to comply by and a draft engineering order.

| | |
|---|---|
| Type and form | Workflow with one model step, request and response |
| What starts it | The engineer from Work Room, when a new directive is received |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's engineering system: one read of the directive's text with every part installed on the fleet |
| Changes | Saves a draft applicability pack on the directive. It raises no order and grounds nothing |

## What it does

- Reads one new directive, its text cut into sentences, the date to comply by, and every part installed on the fleet with its serial number and its modifications.
- Has a model copy, from the directive's sentences, each part number and serial range it applies to and each modification that leaves a part out, with the whole sentence each comes from.
- Holds that answer to the text in code: every sentence letter for letter, every value inside its sentence, and no sentence naming a fleet part or a modification left out.
- Marks each installed part of a part number named, in code: within the range (both ends included) and not left out applies; outside the range, or with the excluding modification embodied, does not apply; no serial or no modification record cannot tell.
- Drafts the engineering order for the parts that apply with the date to comply by, saves the pack as a draft and proposes what the engineer does first.

## What it does not do

- Raise an engineering order, ground or release an aircraft, or change a record.
- Judge whether a directive is right, or read a spare part held in stores.

## What you set up

- A model on the Reasoning tier for the one model step, with temperature 0 and no tools. It copies from the directive and writes no word of the reply.
- The company's engineering system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft directive applicability pack. For the engineer. Not an engineering order or a release to service.", a five-column table (the first column is # and the fifth is called Mark) with one row for each installed part of a part number the directive names, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Airworthiness Directive Applicability Pack".
- **The form.** One field, "Directive": the new directive's id, such as DIR-0603.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `DIR-0603`: three actuators apply, both ends of the range included; one left out by MOD-32-77; two cannot tell; serials or modifications to confirm.
- `DIR-0604`: every air cycle machine of the fleet above the range; no installed part affected.
- `DIR-0699`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The engineer decides the engineering order and which aircraft it covers, and has a serial or a modification record that is not held confirmed.
