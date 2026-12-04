# Software Renewal Usage Brief

Reads a software renewal, a product whose yearly term nears its end, against the renewal rules IT-RN-1 to IT-RN-5, one row for each rule, so that the contract owner decides the seats renewed from a complete picture: how many seats assigned are in use and which are not, how many seats bought are assigned to no one, the contract's minimum, whether the vendor's notice date is still ahead, and what the new term costs at the seats proposed against the term before, each with the sentence of the company's assets system. It renews nothing and writes to no vendor.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The assets system, when a software product's yearly term nears its end |
| How people meet it | Work Room, Automations, with the form; the contract owner reads the result |
| Reads from | The company's assets system: the renewal as raised, the product and its seats, with the seats proposed, the costs and the system's measure of each rule, in one read |
| Changes | Saves a draft renewal usage brief. The renewal, the contract and the seats are unchanged; nothing is renewed, lowered or cancelled, no seat is taken back and no vendor is written to. |

## What it does

- Reads the software renewal, every time. One read gives the renewal as raised (the product, the day the term ends, the vendor's notice date, the price for the new term, the contract's minimum) and what the system worked out: the seats bought, assigned, in use and proposed, the cost of the term before and of the new term, and one standing and one sentence for each rule.
- Writes one row for each rule, IT-RN-1 to IT-RN-5, with the system's sentence and its standing as the mark: in order, lower the seats, for the IT finance manager or rules silent. It works out no count of seats, no count of days and no cost of its own.
- Marks a seat last used exactly 90 days before the brief as not in use, a seat assigned in the 90 days as in use, and a brief on the notice date as in time, each with the system's sentence that says so.
- Names each seat not in use with its holder, as the system gives them.
- Proposes the contract's minimum where the seats in use are below it.
- Marks a new term that costs more than the term before as for the IT finance manager, with both costs.
- Marks a renewal whose notice date has passed as a case the rules hold nothing for.
- Saves the renewal usage brief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Renew, lower or cancel a contract, or take a seat back.
- Write to a vendor or to a seat's holder.
- Weigh whether a holder needs the software, or whether a price is fair.
- Work out a count of seats or a cost of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the assets system's fields and sentences.
- The company's assets system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft renewal usage brief. For the contract owner. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Software Renewal Usage Brief".
- **The form.** One field, "Software renewal": the software renewal's id.
- **What else starts it.** A webhook. When the assets system raises a software renewal as a product's term nears its end, the arrival `renewal-due` calls the workflow's webhook with the software renewal's id. On the simulated company, `POST /admin/simulate/renewal-due` makes one arrive, numbered from `RNW-8901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RNW-8501`: The survey tool, with all 12 seats in use and the price unchanged: every rule in order, renew as bought. Proposal: for the contract owner, renew the seats as bought.
- `RNW-8502`: The screen recording tool, with 9 of 15 seats in use, one seat last used exactly 90 days before and 3 seats assigned to no one: lower the seats. Proposal: for the contract owner, renew at the seats proposed.
- `RNW-8503`: The quality management software, where the vendor's new price makes 9 seats cost more than 10 did: for the IT finance manager. Proposal: for the IT finance manager, approve the higher cost.
- `RNW-8504`: The fleet tracking dashboard, with 6 of 10 seats in use and a contract minimum of 10: the minimum sets the seats proposed. Proposal: for the contract owner, renew at the seats proposed.
- `RNW-8505`: The e-signature service, briefed 5 days after the vendor's notice date: IT-RN-4 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `RNW-8506`: The maintenance planning tool, briefed on the notice date itself, with one seat used 89 days before and one new seat not yet used: every rule in order. Proposal: for the contract owner, renew the seats as bought.
- `RNW-8599`: the system holds no such software renewal. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The contract owner decides the seats renewed. The IT finance manager approves a renewal that costs more than the term before, and the IT manager decides where the renewal rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
