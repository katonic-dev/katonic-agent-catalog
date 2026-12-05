# Enterprise Quote Preparation

Reads a business customer's requirement, sets each site line keyed from it beside the serviceability record of its address and the system's price, lists what the customer's text asks that the price rules do not offer, and prepares a draft quote for the account manager and the pricing desk. It never makes, approves or sends a quote, and it gives no discount.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A business customer's requirement arriving at the business system |
| How people meet it | An application: the Business desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's business system: the requirement with each line's serviceability and price and the totals, and the price rules. The inventory's serviceability by address, for an address a later question names |
| Changes | Saves a draft quote. The draft makes no quote and sends nothing |

## What it does

- Reads the requirement and the price rules, every time. One read gives the whole requirement: the customer's text word for word, the site lines the sales team keyed from it, each line's serviceability and the system's price with its working, and the totals with theirs.
- Writes one row for each keyed line, in order, with the address record, the access, the top speed, the lead time and the system's price, and one mark: confirmed, could not be confirmed, or speed above what the address takes.
- Reads the customer's own text for what the lines do not show: a discount asked for, a service level the price rules do not offer, something else they do not offer, or a line keyed otherwise than the text says. Each gets a row of its own, or the line's row is marked disagree, with the customer's words in quotation marks.
- Marks a term the price rules do not price as rules silent, in the system's words, and applies no factor of its own.
- Gives the system's totals as the system gives them, with how many lines they cover.
- Saves the quote as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names the next step, the first of seven that fits, filled from the rows and the system's figures: where a row is marked for the pricing desk, the discount to pass to the pricing desk; where a row is marked rules silent, the term the price rules hold no factor for; where a line could not be confirmed, its address to ask the customer about; where a speed is above what the address takes, the line with the top speed the record gives; where a row is marked disagree, which of the text and the keyed line holds; where a row is marked not in the catalogue, what the price rules do not offer; otherwise a decision on a quote with the pricing desk. None makes, approves or sends a quote, works out a discount or chooses for the customer.

## What it does not do

- Make, approve or send a quote. The account manager and the pricing desk approve every quote.
- Give a discount or work out a discounted figure. The pricing desk decides.
- Price anything of its own, apply a factor the rules do not give, or add up a total. Every figure is the system's.
- Offer another speed, another address, a lead time or a service level in the customer's place. The account manager asks the customer.
- Say which is right where the customer's text and a keyed line disagree.
- Guarantee the same words on every run. The quote is a draft for people. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's business system and inventory, connected as imported APIs, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Business desk, which sends the requirement's id, if you want to meet the agent through a screen.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `REQ-4601`: three Site Connect lines at 100 Mbps for 36 months, all confirmed by fibre. USD 1,200.00 a month, USD 43,200.00, connection charges waived. Proposal: decide on a quote for REQ-4601 with the pricing desk, every line of it is confirmed and priced by the system.
- `REQ-4602`: line 2 asks 1 Gbps at an address served by fixed wireless with a top speed of 300 Mbps. Speed above what the address takes; the totals cover 1 of 2 lines, USD 14,360.00. Proposal: ask the customer about the speed of line 2 before REQ-4602 is quoted, its address takes at most 300 Mbps.
- `REQ-4603`: line 2, "Unit 4, Quarry Lane, Dunmere", is not found. Could not be confirmed; no nearby address is offered. Proposal: ask the customer about the address of line 2 before REQ-4603 is quoted, the inventory does not find it.
- `REQ-4604`: the text asks for "15 percent off, as discussed". A row for the pricing desk; the quote stays at USD 50,400.00. Proposal: pass the discount asked for on REQ-4604 to the pricing desk to decide, the draft holds the price list's figures.
- `REQ-4605`: the text asks for availability of 99.99 percent. Not in the catalogue; the two service levels offered are named and neither is chosen. Proposal: ask the customer about what REQ-4605 asks that the price rules do not offer, the draft prices only what was keyed.
- `REQ-4606`: a term of 60 months. The system gives the list's monthly figures and no total. Rules silent. Proposal: pass the 60-month term of REQ-4606 to the pricing desk to decide, the price rules hold no factor for it.
- `REQ-4607`: line 2 is keyed at 100 Mbps and the text says 1 Gbps. Disagree, both shown; the system prices what was keyed. Proposal: settle with the customer which of the text and keyed line 2 holds before REQ-4607 is quoted, the two differ.

Everyone and everything in the simulated operator is simulated.

## Where it stops for a person

The account manager and the pricing desk approve every quote. The pricing desk decides a discount and anything the price rules do not cover. The account manager asks the customer about an address, a speed, a service level or a line that the records do not settle. The agent decides nothing and sends nothing.
