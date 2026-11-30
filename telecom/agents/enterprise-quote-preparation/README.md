# Enterprise Quote Preparation

Reads a business customer's requirement, sets each site line keyed from it beside the serviceability record of its address and the system's price, lists what the customer's text asks that the price rules do not offer, and prepares a draft quote for the account manager and the pricing desk. It never makes, approves or sends a quote, and it gives no discount.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A business customer's requirement arriving at the business system |
| How people meet it | An application: the Business desk. Staff can also start it from Work Room, Automations |
| Reads from | The operator's business system: the requirement with each line's serviceability and price and the totals, and the price rules. The inventory's serviceability by address, for an address a later question names |
| Changes | Saves a draft quote. The draft makes no quote and sends nothing |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the requirement and the price rules, every time. One read gives the whole requirement: the customer's text word for word, the site lines the sales team keyed from it, each line's serviceability and the system's price with its working, and the totals with theirs.
- Writes one row for each keyed line, in order, with the address record, the access, the top speed, the lead time and the system's price, and one mark: confirmed, could not be confirmed, or speed above what the address takes.
- Reads the customer's own text for what the lines do not show: a discount asked for, a service level the price rules do not offer, something else they do not offer, or a line keyed otherwise than the text says. Each gets a row of its own, or the line's row is marked disagree, with the customer's words in quotation marks.
- Marks a term the price rules do not price as rules silent, in the system's words, and applies no factor of its own.
- Gives the system's totals as the system gives them, with how many lines they cover.
- Saves the quote as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: complete; with points that could not be confirmed; a discount is asked for; or the price rules do not cover it.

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

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. [`../../BUILD-PLAN.md`](../../BUILD-PLAN.md) says why the plan changed on 30 November 2026.

## Try it

Against the invented operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `REQ-4601`: three Site Connect lines at 100 Mbps for 36 months, all confirmed by fibre. USD 1,200.00 a month, USD 43,200.00, connection charges waived. Proposal: complete.
- `REQ-4602`: line 2 asks 1 Gbps at an address served by fixed wireless with a top speed of 300 Mbps. Speed above what the address takes; the totals cover 1 of 2 lines, USD 14,360.00.
- `REQ-4603`: line 2, "Unit 4, Quarry Lane, Dunmere", is not found. Could not be confirmed; no nearby address is offered.
- `REQ-4604`: the text asks for "15 percent off, as discussed". A row for the pricing desk; the quote stays at USD 50,400.00. Proposal: a discount is asked for.
- `REQ-4605`: the text asks for availability of 99.99 percent. Not in the catalogue; the two service levels offered are named and neither is chosen.
- `REQ-4606`: a term of 60 months. The system gives the list's monthly figures and no total. Rules silent. Proposal: the price rules do not cover it.
- `REQ-4607`: line 2 is keyed at 100 Mbps and the text says 1 Gbps. Disagree, both shown; the system prices what was keyed.

Everyone and everything in the invented operator is invented.

## Where it stops for a person

The account manager and the pricing desk approve every quote. The pricing desk decides a discount and anything the price rules do not cover. The account manager asks the customer about an address, a speed, a service level or a line that the records do not settle. The agent decides nothing and sends nothing.
