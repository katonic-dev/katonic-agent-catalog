# Air Cargo Quote Draft

Works one forwarder's cargo enquiry into a draft quote, for the cargo sales agent: the chargeable weight, the rate, the surcharges and the total from the tariff, any dangerous goods limit, and each flight of the route on the days asked marked space, no space, cannot tell or not carried.

| | |
|---|---|
| Type and form | Workflow with one model step, request and response |
| What starts it | The cargo sales agent from Work Room, when a forwarder's enquiry arrives |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's operations system: one read of the enquiry's text with the tariff, the dangerous goods list and the flights of the coming days |
| Changes | Saves a draft quote on the enquiry. It sends no quote and holds no space |

## What it does

- Reads one cargo enquiry, its text cut into sentences, with the stations, the cargo tariff of each route, the surcharges, the dangerous goods list and the flights of the coming seven days with the space free on each.
- Has a model copy, from the enquiry's sentences, the pieces, the total weight, the size of a piece, the route, the days and any UN number, each with the whole sentence it comes from.
- Holds that answer to the text in code: every sentence letter for letter, every value inside its sentence, each place one station, each day a date, and no UN number left out.
- Works out the quote in code: the volume weight, the chargeable weight (the higher, up to the next whole kilogram), the rate of the highest weight break reached, the minimum charge, the fuel and security surcharges, the dangerous goods fee and the total.
- Marks each flight of the route on the days asked: space where the space free is at least the weight (exactly enough is enough), no space, cannot tell where a booking on it has no weight recorded, and not carried where the dangerous goods may not go on a passenger aircraft.
- Saves the quote as a draft and proposes what the cargo sales agent does first.

## What it does not do

- Send a quote, hold or book space, or give a discount.
- Accept dangerous goods: it shows only what the airline's list allows on a passenger aircraft.

## What you set up

- A model on the Reasoning tier for the one model step, with temperature 0 and no tools. It copies from the enquiry and writes no word or figure of the quote.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft cargo quote. For the cargo sales agent. Not sent to the forwarder and no space held.", a five-column table (the first column is # and the fifth is called Mark) with one row for each flight of the route on the days asked, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Air Cargo Quote Draft".
- **The form.** One field, "Cargo enquiry": the enquiry's id, such as CQE-5301.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `CQE-5301`: the volume weight is chargeable; one flight exactly full enough, two without space; a quote to check and send.
- `CQE-5302`: batteries for cargo aircraft only; not carried on any flight; a consignment to decline.
- `CQE-5303`: paint exactly at the passenger aircraft limit; one flight's space not told; space counts to complete.
- `CQE-5399`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The cargo sales agent decides the quote and sends it, has a space count completed, and declines a consignment the airline cannot carry.
