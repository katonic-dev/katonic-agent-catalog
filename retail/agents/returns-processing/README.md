# Returns Processing

Checks a return request against the company's returns policy, says which condition it meets or fails, and prepares the proposal and the message to the customer. A person in the care team approves or refuses. The agent issues no refund.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new return request arriving in the orders system. Staff can also start it from Work Room, Automations with a request number |
| How people meet it | An application: the customer care desk |
| Reads from | The company's orders system: the list of requests, the request, the order it is on and the returns policy |
| Changes | Saves its assessment as a draft. The draft changes no status |

## What it does

- Reads the request, the order it is on and the returns policy.
- Checks the policy in a fixed order, in code: the order line and quantity, the section on damaged or faulty items, the window, the category, and the condition of the item.
- Shows each condition it checked as met, not met or does not apply, with the condition's number and words.
- Proposes approve, refuse or refer to a person, names the condition that decides, and for an approval works out the refund from the price paid.
- Drafts the message to the customer, with no promise of a date.
- Saves the assessment as a draft and writes the reply only when the system says the assessment it built was applied.
- Ends on one fixed line: "Nothing was approved or refused, and no refund was issued."

## What it does not do

- Approve or refuse a return. The orders system has operations for both, and this agent is not given them. A message that asks for either, or for a refund to be paid, stops before any request is read.
- Issue a refund, or say that one has been paid.
- Make an exception or offer goodwill. Those are for the Customer Care Team Leader.
- Doubt what the customer reports. It takes the condition and the reason as the request states them.
- Look at past cases. The policy decides.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's orders system, connected as an imported API, with the five operations listed for it in [`agent.yaml`](agent.yaml) and no others. In particular, do not attach the operations that approve or refuse a return.
- Your own returns policy, served by the orders system with its conditions as data. The simulated retailer's is [`../../policy-library/returns-policy-v3.0.md`](../../policy-library/returns-policy-v3.0.md), and the orders system serves the same text.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

Every condition is checked by code from the request's own fields, and code writes the reply and the message to the customer. A request the system does not hold stops the run with a sentence, and nothing is saved. To start it when a request arrives, subscribe the workflow's webhook to the retailer's `return-request` event.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the return requests section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `RR-2611-01`: inside the window, unopened. Approve, 64.00.
- `RR-2611-02`: asked for on day 38. Refuse under condition 1.2.
- `RR-2611-03`: chilled food. Refuse under condition 3.1.
- `RR-2611-04`: opened, no fault. Refuse under condition 2.2.
- `RR-2611-05`: opened and faulty. Approve under condition 5.2, 34.50.
- `RR-2611-07`: damage reported on day 15. Condition 5.3: it goes to the Customer Care Team Leader.
- `RR-2611-10`: asked for on day 30, which is inside the window. Approve, 46.00.
- Ask it to approve a return and pay the refund. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A person in the care team approves or refuses every return, and a refund follows only from that approval. A request the policy does not decide goes to the Customer Care Team Leader, and an item of clothing reported opened goes to a person in the care team, who reads the customer's words.
