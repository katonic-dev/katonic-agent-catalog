# Resolutions desk

The settings folder that turns the Katonic case desk into the resolutions desk of a company's customer service team. Four kinds of case sit in one queue: the reply to a customer's latest message on a ticket, the escalation check of a ticket or the day's list, the final response to a complaint, and the check of a refund request. Each kind goes to its own agent. The adviser who owns the ticket, the customer service lead, the complaints handler or the refunds and credits officer decides.

Tarnwell Group (a simulated company), its customers, contacts, staff, tickets, orders, complaints and refund requests are simulated.

## The four kinds of case

| Kind | Agent | What the agent does | Who decides | Decisions |
|---|---|---|---|---|
| Reply | [Reply Drafting](../../agents/reply-drafting/README.md) | The reply due, the writer, the order, the delivery records, each article, any refund or credit, each open promise and what is asked (RD-1 to RD-9), and the reply under the heading "Reply" | The adviser who owns the ticket | Use the draft; a decision first; settle a record first; send back |
| Escalation | [Escalation Preparation](../../agents/escalation-preparation/README.md) | One ticket's escalation checks, or the day's list (ES-1 to ES-9) | The customer service lead | Escalate; nothing to escalate; settle a record first; send back |
| Complaint | [Complaint Response Drafting](../../agents/complaint-response-drafting/README.md) | The acknowledgement, the final response due, the timeline, each point, the remedy, the handler and the referral (CM-1 to CM-9), and the response under the heading "Final response" | The complaints handler; the customer service lead above the handler's limit | Approve the response; decline the response; settle a record first; send back |
| Refund request | [Refund Eligibility Check](../../agents/refund-eligibility-check/README.md) | The order and payment, the window or warranty, made to order, the quantity, the amount, the account and who decides (RF-1 to RF-9) | The refunds and credits officer; the customer service lead or the managing director above the officer's limit | Accept the check; back to the adviser; settle a record first; send back |

Each instruction opens with the request and then repeats, word for word, the "Reading the ...", "How to work", "Writing the reply" or "Writing the final response", "Output", "The marks" and "What you do not do" sections of the agent's `instructions.md`. [`demo-company/tests/test_resolutions_desk_cases.py`](../../../demo-company/tests/test_resolutions_desk_cases.py) fails when they drift apart.

## What the desk does not do

A decision records what a member of the team decided, and nothing more. The desk sends, refunds, credits, escalates, reassigns and closes nothing, and calls no change operation of the company, `send_complaint_response` included. "Approve the response" is the same act as the approval step of Complaint Response Drafting's workflow; only that workflow's own step records the response as sent. The person who entered a case cannot decide it.

## Marks

Quiet, grey with a tick: met, within, found, current, listed. Quiet, grey with a dash: nothing found, does not apply. Amber with an exclamation mark: pending, open, escalate, above the limit, not current. Red with a cross: not met, passed. Blue: control point. The brand colour with a not-equal sign: disagree. Amber with a question mark: rules silent. One chip per case, the first that fits: control point, records disagree, rules silent.

## The twenty-nine demo cases

Reply: TKT-4121 to TKT-4125 and TKT-4199 (not held). Escalation: TKT-4151 to TKT-4156, the day's list for 30 Nov 2026 and TKT-4199 (not held). Complaint: CMP-4701 to CMP-4706 and CMP-4799 (not held). Refund request: RFD-4601 to RFD-4607 and RFD-4699 (not held). `cases.json` is written last to first. Each stand-in reply in `demo-replies.json` is the workflow's own reply from its `step.py` for 30 Nov 2026, with the model's part of Reply Drafting and Complaint Response Drafting played by the right answers in `demo-company/tests/resolutions_desk_workflow.py`, and the Saved line saying it comes from the stand-in.

## What the engine cannot do here

- **The approval buttons show on every complaint.** The design wants "Approve the response" and "Decline the response" only on a draft ready to approve; the engine shows a kind's whole list. The marked button follows the proposal, and on a complaint to settle first it is "Settle a record first".
- **"Approve the response" on the desk does not reach the workflow.** The desk and the workflow's approval step are not joined.
- **One chip per case.** The day's list holds a control point, records that disagree and rules silent, and shows only the control point chip; its rows show all three.
- **A case not held still shows its kind's buttons.** The person removes it.

## Run it

```bash
DESK_CONFIG=../katonic-agent-catalog/customer-service/desks/resolutions/desk.config.json \
KATONIC_BASE_URL=<the platform's agent API address> KATONIC_API_KEY=<a key with the Chat scope> \
REPLY_DRAFTING_AGENT_ID=<id> ESCALATION_AGENT_ID=<id> COMPLAINT_RESPONSE_AGENT_ID=<id> REFUND_CHECK_AGENT_ID=<id> \
KATONIC_AGENT_ID=<any of the four> SEED_DEMO=true npm start
```

Without a platform: `DESK_CONFIG=... PORT=8961 node demo/fake-platform.js`, then start the desk with `KATONIC_BASE_URL=http://127.0.0.1:8961`.
