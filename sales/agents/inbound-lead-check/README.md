# Inbound Lead Check

For a lead that arrives from the web form, a trade show list or a call, sets out everything the sales development lead needs to decide on it: the kind of enquiry, the country, the company's size, the industry, the contact's consent, the email domain, the competitor list, any account or open lead already held for the company, and the fit score with its band, each with the company sales system's sentence. A lead whose web domain is on the competitor list is named as a control point in a row of its own, as the record that holds it, accusing no one. It contacts no one and assigns the lead to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A lead arriving (the company's arrival `inbound-lead`), or the lead handed to the desk |
| How people meet it | Inbound leads: the Leads and accounts desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's sales system: the lead as received, any company register extract, the served list, the competitor list, the accounts and open leads held, and the system's measure of each check and the score, in one read |
| Changes | Saves a draft check on the lead. The draft contacts no one and assigns no owner |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the lead, every time. One read gives the lead as received (the company, its web domain, country, town, employees and industry, the enquiry's words, the contact, the consent, the budget and timing as stated, the channel and any company register extract) and what the system worked out: a standing and a sentence for each of the nine checks, and the score by each record that gives the company's size.
- Writes one row for each check, in the rules' order, with the system's sentence and its standing as the mark: met, not met, found, nothing found, sales-ready, nurture, control point, disagree or rules silent. It judges no row again and works out no score.
- Meets the size at exactly 20 employees and marks a score of exactly 80 sales-ready, with the system's sentence.
- Where the lead's form and a company register extract give a different size, gives the check and the score each way and chooses neither.
- Where the enquiry is a request to resell, marks it rules silent: the rules cover a company that would buy for its own use.
- Names each account or open lead already held with the same web domain, with its owner.
- Names a web domain on the competitor list in the row of the competitor list, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready for an account executive; to nurture; back to marketing, a requirement not met; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Contact a lead, write to a customer or a contact, or book a call.
- Assign a lead to an owner, pass it to an account executive or send it back to marketing.
- Work out a score or a count of its own, or mark a row by its own reading.
- Judge a person or a company, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for the sales development lead. Run the tests on your own model before you rely on it.

## What you set up

- The company's sales system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of a lead already gives the served list, the competitor list and the accounts and open leads held, so the agent reads nothing apart.
- For the chat form the tests try, a model for the Reasoning tier.
- The Leads and accounts desk, which sends the lead's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the lead, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_inbound_lead_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft inbound lead check. For the sales development lead. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Check cell is never a dash) with one row for each check, and a last line that starts "Proposal:".
4. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Inbound Lead Check".
- **The form.** One field, "Lead", the lead's id.
- **What a run does.** It takes the message "Check inbound lead" with the lead's id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The company's arrival `inbound-lead`, which adds a lead from LD-1470 upward, a sales-ready lead and a lead to nurture in turn.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `LD-1401`: Wraysbury Facilities, exactly 20 employees and exactly 80 points. Proposal: ready for an account executive.
- `LD-1402`: Corvey Building Services, from a trade show list with no consent recorded; ACC-1205 and ACC-1214 already hold its domain. Proposal: back to marketing, a requirement not met.
- `LD-1403`: Brackley Valve Works, whose domain is on the competitor list: a control point. Proposal: a control point first.
- `LD-1404`: Ormsby Housing Partnership, 45 employees by the form and 12 by the company register extract CRX-5521. Proposal: the records disagree.
- `LD-1405`: Selworthy Trade Supplies asks to resell the fittings, which the rules do not cover. Proposal: the rules do not cover it.
- `LD-1406`: Tarrant Rail Services, every check met and a score of 60. Proposal: to nurture.
- `LD-1499`: the system holds no such lead. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The sales development lead decides on the lead: ready for an account executive, to nurture or back to marketing. The sales development lead settles records that disagree, looks at a lead from a company on the competitor list before anyone contacts it, and decides on a request to resell with the partner manager. The agent decides nothing, judges no one and changes nothing.
