# Partner Deal Registration Check

For a deal a partner registers, sets out everything the partner manager needs to decide on it: the partner's agreement on the date submitted, the tier's limit against the value, whether the account is a customer, whether the account is already in play, the products against the partner price list and who entered the registration, each with the company sales system's sentence. A registration entered by the partner manager who decides it is named as a control point in a row of its own, as the record that holds it, accusing no one. It approves nothing and writes to no partner.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A partner submitting a deal registration (the company's arrival `deal-registration`), or the registration handed to the desk |
| How people meet it | Deal registrations: the Leads and accounts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the registration with the value by each record, the partner's agreement and tier, the account's customer link, its open opportunities and other registrations, the products, and the system's measure of each check, in one read |
| Changes | Saves a draft check on the registration. The draft approves nothing and sends nothing |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the registration, every time. One read gives the registration as held (its partner, account, what it is for, products, the value by each record, who entered it and when) and what the system worked out: a standing and a sentence for each of the six checks.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, not met, nothing found, control point, disagree or rules silent. It judges no row again and works out no amount.
- Marks a value exactly the tier's limit within it, with the system's sentence.
- Names each open opportunity and each other partner's registration in force on the account, with the day it runs to.
- Where the registration form and the partner portal give a different value, gives the tier check each way and chooses neither.
- Where a product is a service the partner price list does not hold, marks it rules silent.
- Names a registration entered by the partner manager who decides it in the row of who entered it, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to approve; back to the partner, a requirement not met; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Approve or refuse a registration.
- Write to a partner, or change an account, an opportunity or a registration.
- Work out an amount against a limit or the day a registration runs to, or mark a row by its own reading.
- Judge a person or a partner, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the partner manager. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The registration's read already gives the partner's agreement, the account's links and the products, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Leads and accounts desk, which sends the registration's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the registration, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_deal_registration_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft deal registration check. For the partner manager. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Partner Deal Registration Check".
- **The form.** One field, "Deal registration", the registration's id.
- **What a run does.** It takes the message "Check deal registration" with the registration's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `deal-registration`, which adds a registration from DR-2270 upward on a new prospect: a gold partner within its tier, and a silver partner over its limit, in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DR-2201`: Fenmarch Installations, gold, USD 250,000.00, exactly the limit. Proposal: ready to approve.
- `DR-2202`: Wendover Trade Partners on Hexworthy Marine, where OPP-1531 is open and DR-2211 is in force to 19 Jan 2027. Proposal: back to the partner, a requirement not met.
- `DR-2203`: entered by the partner manager who decides it: a control point. Proposal: a control point first.
- `DR-2204`: Holloway Heating Partners, silver; USD 46,000.00 by the form and USD 64,000.00 by the portal. Proposal: the records disagree.
- `DR-2205`: press-fit tees and planned maintenance, a service the partner price list does not hold. Proposal: the rules do not cover it.
- `DR-2299`: the system holds no such registration. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The partner manager decides on the registration and approves it in the partner portal, settles two values that disagree, decides on a service on a registration, and has a registration they entered themselves looked at. The agent decides nothing, judges no one and changes nothing.
