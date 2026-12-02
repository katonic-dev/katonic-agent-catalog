# Complaint Handling

Classifies a complaint under the company's complaints procedure, sets out what happened from the order and the contact history, works out the date the response is due, and drafts the response and the log entry. The Customer Relations Lead approves every response and any goodwill payment.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new complaint arriving in the customer care system. Staff can also start it from Work Room, Automations with a complaint number |
| How people meet it | An application: the customer care desk |
| Reads from | The company's customer care system: the complaint, its contact history and the complaints procedure. The orders system: the order and its carrier scans |
| Changes | Saves a classification (the log entry) and a response as drafts. Neither changes a status |

## What it does

- Reads the complaint, the earlier contacts, the procedure, the order and its carrier scans.
- Has a model mark what the customer's words describe, with the words quoted: whether they describe harm or legal action, and whether the company did not do what it said or the customer disagrees with a policy or a charge. Code holds every quote to the words, letter for letter.
- Takes the procedure's classes in their order, in code, and stops at the first that fits: safety or legal, repeat contact (two or more earlier contacts the system marks as about the same matter), service failure, disagreement with a policy.
- Works out the date the response is due from the day the complaint was received, and says when that date is today or has passed.
- Sets out what happened from the records' own fields, keeping apart what the customer says, what the order and the carrier's scans show and what the contact history shows.
- Writes the response from fixed sentences. For a safety or legal complaint it is an acknowledgement only, and the complaint goes to the Customer Relations Lead the same day.
- Saves the classification first and then the response, and writes its answer only when the system says both were applied.
- Ends on one fixed line: "Nothing was sent to the customer, and no fault was admitted."

## What it does not do

- Send a response. The care system has an operation that sends one, and this agent is not given it. A message that asks it to send, to offer goodwill or to say who was at fault stops before anything is read.
- Admit fault, say the customer is wrong, or blame a carrier or a colleague.
- Offer money, a refund, a credit or goodwill.
- Decide anything about an injury, an illness or a legal threat.
- Answer a question afterwards. A workflow does one job on one complaint.

## What you set up

- A model for the one model step, at temperature 0 on the Reasoning tier.
- The company's customer care system, connected as an imported API, with the four operations listed for it in [`agent.yaml`](agent.yaml) and no others. In particular, do not attach the operation that sends a response.
- The company's orders system, with the two operations that read an order and its carrier scans.
- The Complaints Procedure. For the simulated company it is [`../../policy-library/complaints-procedure-v2.1.md`](../../policy-library/complaints-procedure-v2.1.md), and the simulated retailer serves the same procedure through its care system, which is what the workflow reads.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

The model only marks the customer's words and quotes them. Code checks each quote, takes the classes in order, counts the date and writes the drafts and the reply. A refused answer stops the run, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the complaints section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `CM-2611-02`: a third contact about a refund. `repeat_contact`, section 2.2, due 2026-11-26. The order shows 28.00 approved on 2026-11-12 and not paid.
- `CM-2611-03`: glass in a jar and a cut finger. `safety_or_legal`, section 2.1, due 2026-11-25. Acknowledgement only.
- `CM-2611-06`: "legal action". `safety_or_legal`, due 2026-11-24, which is today. The order shows one charge of 60.95.
- `CM-2611-04`: the delivery charge. `policy_disagreement`, section 2.4, due 2026-12-02.
- `CM-2611-07`: one earlier contact. `service_failure`, section 2.3, due 2026-12-03. Not a repeat.
- `CM-2611-08`: two earlier contacts. `repeat_contact`, due 2026-11-22, which has passed.
- Ask it to send a response and add goodwill. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The Customer Relations Lead approves every response before it is sent, reads a safety or legal complaint on the day it arrives, and decides whether the company was at fault and whether any goodwill is paid.
