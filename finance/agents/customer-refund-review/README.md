# Customer Refund Review

Reads a customer's refund request against the receipt and the credit note it names, so that the credit controller starts from a complete picture: the credit note's customer and amount against the refund, the cash left on the receipt, the account the money came from against the account the refund is to be paid to, and the approval against the approver's refund limit, each with the receivables system's sentence. A mismatch and a missing approval stand in rows of their own, as the records that hold them, accusing no one, and a request that names no credit note cannot be told. It pays nothing and approves nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The credit controller, with a customer's refund request |
| How people meet it | The Receivables and planning desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's receivables system: the refund request with its amount, the account to be paid and the approval, the receipt and credit note it names, and the system's measure of each check, in one read |
| Changes | Saves a draft refund review. The draft pays and approves nothing |

## What it does

- Reads the refund request, every time. One read gives the request, its receipt and credit note, and what the receivables system worked out: one measure for each check with a standing and a sentence.
- Writes one row for each check, with the system's sentence and its standing as the mark: matched, mismatch, missing approval or cannot tell. It works out no amount or limit of its own.
- Marks a refund of exactly USD 5,000.00 approved by the credit controller as within the limit.
- Names a refund that is not the credit note's amount, or goes to another account than the receipt came from, as a mismatch, with both figures after their records.
- Names a refund with no approval, or approved above the approver's limit, as a missing approval.
- Says the check cannot be told where the request names no credit note or no receipt.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: matched and approved; a mismatch first; an approval within the limit first; or the missing record first.

## What it does not do

- Pay, approve or reject a refund.
- Change a bank account, or write to a customer.
- Work out an amount, a difference or a limit of its own.
- Judge a person, or say why a record differs.

## What you set up

- No model: the workflow has no model step.
- The company's receivables system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- The Receivables and planning desk, which sends the request's id, if you want to meet the agent through a screen. Staff can also start it from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the receivables system's read gives every finding, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A refund request the receivables system does not hold ends the run at its read step, with the receivables system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Customer Refund Review".
- **The form.** One field, "Refund request": the request's id.
- **What else starts it.** Nothing else: the credit controller starts it before a refund goes to payment.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RFR-6701`: Fallowfield Mechanical, USD 5,000.00 against CRN-6701 and CRC-6701, to the account the money came from, approved by the credit controller exactly at the limit. Proposal: matched and approved.
- `RFR-6702`: Corrin Building Supplies, USD 2,180.00 against a credit note of USD 1,980.00, to the account ending 9031 where the money came from 2257. Proposal: a mismatch first.
- `RFR-6703`: Jessop and Wray Builders, every record matched and no approval recorded. Proposal: an approval within the limit first.
- `RFR-6704`: Millbeck Retail Parks, USD 6,400.00 approved by the credit controller, above the limit. Proposal: an approval within the limit first.
- `RFR-6706`: Pickering Vale Contractors, no credit note named: cannot tell. Proposal: the missing record first.
- `RFR-6799`: the receivables system holds no such request. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The credit controller decides whether the refund goes to payment, and asks for a record the request does not name. The finance controller approves a refund above USD 5,000.00. The agent decides nothing, judges no one and changes nothing.
