# Complaint Handling

Classifies a customer's complaint, gathers the customer's history and the records it points at, and drafts the response and the entry for the complaints log, with the dates the bank's procedure sets.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A complaint arriving at the bank. The bank's complaints system can announce one through its event for new complaints |
| How people meet it | An application: the Complaints desk |
| Reads from | The bank's complaints system: the complaint, its linked records, the customer's earlier complaints and the complaints procedure. The bank's customer records: the customer |
| Changes | Saves a draft classification and a draft response. The drafts send nothing and move no money |
| Website page | [katonic.ai/use-cases/banking-complaint-handling-agent](https://www.katonic.ai/use-cases/banking-complaint-handling-agent) |

## What it does

- Reads the complaint with the customer's own words, the dates the procedure sets, the linked records (accounts, transactions, cards, payments, investigations, loans and loan applications) and the customer's earlier complaints.
- Classifies it by the procedure's categories, with a severity and a priority, by fixed rules over the records and the procedure's rule for severity.
- Has one model step tie each of the customer's sentences to the records it speaks of, and name a reason the procedure gives for a customer who may be vulnerable only where the words state one. Code holds that answer to the words.
- Marks each record supports the complaint, does not support it, procedure point or needs a person by fixed rules, with the customer's own sentences beside it and the record id or the procedure clause.
- Works out the acknowledgement date, whether it was on time or late or never sent, the final response date and the working days left.
- Flags a customer who may be vulnerable, with the reason from the customer's own words. It does not diagnose.
- Writes the response to the customer in fixed sentences, in the order the procedure sets, with the right to escalate written in full, and the log entry.
- Saves the classification and the response as drafts, and says so only if the system's reply says they were applied.
- Writes every date as 18 Nov 2026, in plain statements, with no count of marks in the Summary, and a placeholder where the name and direct line of the person who answers go.
- Ends with one proposal line. Its first sentence gives the outcome, any redress and any priority handling or urgency.

## What it does not do

- Send a response, credit redress, replace or unblock a card, or change any record. The complaints officer approves and sends the response, and any redress is credited when the officer sends it.
- Offer redress the procedure does not allow, or offer it to end a complaint.
- Promise a result that a person decides, such as the review of a credit decision.
- State a cause that the records do not give, or invent the name and direct line of the person who answers further questions.
- Guarantee the same reason and the same sentences beside each record on every run: they rest on the model step. The review and the response are drafts for the officer. Run the tests on your own model before you rely on it.
- Write a letter of its own for each customer. The response is fixed sentences filled with the records' fields.

## What you set up

- A model for the Reasoning tier, for the one model step.
- The bank's complaints system and customer records, connected as imported APIs, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- The [Complaints desk](../../desks/complaints/README.md), which sends the case, if you want to meet the workflow through a screen. It needs the case desk engine that reads `DESK_CONFIG`. The workflow takes only the complaint's id from the desk's message.
- A tool approval policy that auto-approves the two draft saves, as `changes` in [`agent.yaml`](agent.yaml) says.

## Build it

The agent is a workflow of fixed steps. The steps, the code of each Code step, the model step's prompt and how to build it by hand are in [`workflow/README.md`](workflow/README.md); the trigger, the form and what to check once built are in [`workflow.yaml`](workflow.yaml). The reply's shape is set in [`instructions.md`](instructions.md), and code writes it: a "Summary" heading, the heading "Draft review. For the complaints officer. Not issued.", a seven-column table, the draft response, the log entry, and a last line that starts "Proposal:". The tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated bank at its starting data, started with BANK_TODAY=2026-11-24:

- `CMP-1001`: Anselm Drozdowich (CUS-1009). The monthly account fee of USD 12.00 was taken twice on ACC-1009-01. Fees and charges, severity low, upheld. Refund one fee, USD 12.00, and apologise. An earlier complaint, CMP-0901, was not upheld and is a different matter.
- `CMP-1002`: Rosalind Heathcote-Brae (CUS-1014). Payment PAY-6001 arrived late. Payments, not upheld, no bank error. Explain with the dates in the timeline of the payment, which was credited 3 days after it was sent, with status ACSC in its status report. The investigation INV-5001 is open. No redress.
- `CMP-1003`: Isolde Pennywhistle (CUS-1016). Loan LAP-8010 was declined. Lending decision, not upheld, not a service failure: debt to income is 0.48 against the 0.40 limit of MTB-POL-030. Explain the reason and how to ask for a review. Promise nothing.
- `CMP-1004`: Ilvane Marrowick (CUS-1001). Her husband died 18 days ago and her card CRD-2004 was blocked by the deceased accounts process. Possibly vulnerable, a recent bereavement. Priority, one named person, a kind plain letter. Upheld: the card is her own and the process is for the cards of the person who died. The card is to be replaced, by a person, with an apology.
- `CMP-1005`: Sabine Tarrowgate (CUS-1003). Received 13 working days ago and never acknowledged. Admit the acknowledgement is 11 working days late and apologise. The final response is due in 2 working days, so it is urgent. The customer says she has held her account for more than ten years. The customer record does not show that. Upheld on the missing acknowledgement; the reference letter itself needs a person.

Everyone and everything in the simulated bank is made up.

## Where it stops for a person

The complaints officer approves every response and sends it. A card replacement or a refund is made by a person. A possibly vulnerable customer is handled by one named person.
