# Supplier Insurance and Certificate Check

For one supplier, reads the certificates it holds against those its supply kind needs, one row for each kind, so that the supplier onboarding officer starts from a complete picture: in date, expiring within 60 days, expired, missing, or held with no valid-until date so that it cannot be told, each with the company procurement system's sentence. It writes to no supplier, asks for no certificate and blocks or approves no supplier.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first working day of each month, one run for each supplier with a supply kind recorded, or the supplier onboarding officer for one supplier |
| How people meet it | Work Room, Automations, where staff start it with the supplier's vendor id |
| Reads from | The company's procurement system: the vendor from the register, its supply kind and the kinds of certificate it needs, every certificate held, and the system's measure of each kind, in one read |
| Changes | Saves a draft certificate check. The draft asks no supplier for anything |

## What it does

- Reads the supplier, every time. One read gives the vendor, its supply kind (goods delivered, or services on site) and the kinds of certificate that kind needs (CE-1), every certificate held with its issuer, number, dates and cover, and what the system worked out: a standing and a sentence for each kind needed.
- Writes one row for each kind needed, with the system's sentence and its standing as the mark: valid, expiring, expired, missing or cannot tell. It works out no date and no count of days of its own.
- Marks a certificate valid until exactly 60 days ahead as expiring, and one valid until 61 days ahead as valid, with the system's sentences.
- Where two certificates of one kind are held, gives the system's sentence, which reads the later and names the other.
- Marks a certificate with no valid-until date as cannot tell, and guesses no date.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every certificate in date; certificates expiring soon; missing certificates to obtain; expired certificates to renew; or the records cannot tell.

## What it does not do

- Write to a supplier or ask it for a certificate.
- Block, suspend or approve a supplier, or change a certificate.
- Work out a date, a count of days or a cover of its own, or mark a row by its own reading.
- Judge whether a supplier can be trusted.

## What you set up

- No model: the workflow has no model step.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the company's read gives every finding, date and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A vendor the register does not hold ends the run at its read step, with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Supplier Insurance and Certificate Check".
- **The form.** One field, "Supplier (vendor id)".
- **What else starts it.** A clock on the first working day of each month, one run for each supplier with a supply kind recorded. With the company's date pinned at 30 Nov 2026 the next clock day does not come, so the cases are run by hand.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `VEN-510`: three certificates in date, the quality management certificate valid until 30 Jan 2027, 61 days ahead, one day past the window. Proposal: every certificate in date.
- `VEN-538`: the public liability insurance expired on 20 Nov 2026, 10 days ago. Proposal: expired certificates to renew.
- `VEN-530`: the employer's liability insurance valid until 29 Jan 2027, exactly 60 days ahead, and the health and safety certificate, 41 days ahead, both expiring. Proposal: certificates expiring soon.
- `VEN-529`: no health and safety certificate held, which services on site need. Proposal: missing certificates to obtain.
- `VEN-531`: the employer's liability insurance held with no valid-until date: cannot tell. Proposal: the records cannot tell.
- `VEN-599`: the register holds no such vendor. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The supplier onboarding officer decides what is asked of the supplier and settles a certificate with no valid-until date. The agent decides nothing, judges no supplier and changes nothing.
