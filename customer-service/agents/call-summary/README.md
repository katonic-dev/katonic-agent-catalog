# Call Summary

After a call, reads the transcript and drafts the after-call note for the adviser who took it: why the customer called, in the caller's words, each order and ticket the call named, read back from the records, each commitment the adviser made checked against the follow-up recorded for it, each promise of money or goods against the record behind it, what was left open, and the reason and outcome codes it proposes. Every quote is held to the transcript line it cites and every figure to the transcript and the records. The support system adds the identity check, a part not recorded and a third party. It proposes one next step. It decides nothing: it records nothing on the ticket, names and scores no adviser and reads no mood.

## Agent details

| | |
|---|---|
| How it is started | A call that ends (the event `call-ended`), or by hand from Work Room, Automations, with the call's id |
| How complex | A graph of eleven steps: two reads, one model agent, four Code steps, the check operation and the save |
| Model agents | One: the call reader, a published chat agent with six read tools of the support system |
| Model tier | Reasoning |
| Systems it reads | The company's support system only |
| What it changes | Saves a draft after-call note. Nothing is recorded on the ticket and no record is changed |
| How people meet it | The Contacts desk, and Work Room, Automations |

## What the model does, and what code does

The model, the call reader:

- reads the transcript and goes back for the orders and tickets the call names, and the ticket it is linked to;
- finds the reason for the call and quotes the caller's words, with the line they are on;
- finds each commitment the adviser made and each promise of money or goods, and asks the support system whether a follow-up is recorded for each and what record stands behind each promise;
- notices what was left open, such as a second matter passed to another team;
- proposes one reason code and one outcome code from the list, and writes the note.

Code:

- holds every quote to the transcript line it cites, every commitment and promise to a line the adviser spoke, every code to the list and every id to what the system holds;
- holds every figure in the findings and the note to the transcript and to the records the system reads back, so a price, a quantity or a total the call and the records do not hold is refused;
- refuses an answer that names an employee or reads the caller's mood;
- stops when the model's follow-ups are not the system's;
- adds the system's rows (the identity check, a part not recorded, a third party, an order on the ticket that differs, the record behind each promise), chooses the proposal, saves the draft and writes the reply.

## Example run

The message: "Summarise call CALL-4306." It is an eleven and a half minute call from Quenby Industrial Estates about cracked gate valves on ORD-4516.

The look-ups a right run makes: read the transcript; list the codes; read ORD-4516 and TKT-4104; ask the system to check the records, the commitment lines 7, 8, 10 and 12 and the promise on line 8.

The findings it writes, in its own words, each with its quote and line: the reason, "5 of the 16 valves are cracked and leaking at the joint" (line 2), code RSN-2; ORD-4516, 16 gate valves at USD 61.00 each, USD 976.00 in all, which the order bears out; the collection of the five cracked valves (line 7); five replacement valves on the next delivery round (line 8), money or goods promised; a call back by 2 Dec 2026 about holding the invoice (line 10); the yearly service of the boiler house at Quenby Court passed to the maintenance team (line 12), left open; outcome OUT-5.

What code added: the identity checked at 1:10, before the first account detail at 1:30; a follow-up recorded on TKT-4104 for line 7 and none for lines 8, 10 and 12; no refund or credit record behind the replacement on line 8. The proposal: for the adviser, a control point first. A note that said "a credit of USD 305.00" would have been refused, since neither the call nor the records hold that figure.

The draft saved: version 1 on CALL-4306, by "Call Summary (model-led)". Nothing is recorded on TKT-4104.

## Architecture

```mermaid
sequenceDiagram
    participant Desk as Contacts desk
    participant WF as Workflow
    participant Reader as Call reader (model agent)
    participant Support as Support system
    Desk->>WF: Summarise call CALL-...
    WF->>WF: Code: find the call id
    WF->>Support: Read the transcript as recorded
    WF->>Support: List the reason and outcome codes
    WF->>Reader: Summarise call CALL-...
    Reader->>Support: Reads it chooses: transcript, codes, orders, tickets, the checks
    Reader-->>WF: One JSON object: findings, codes and the note
    WF->>WF: Code: check every quote, line, code and id, no adviser named, no mood read
    WF->>Support: Work out the checks: identity, follow-ups, records behind each promise
    WF->>WF: Code: hold the answer and every figure to the checks and the records, choose the proposal
    WF->>Support: Save the note as a draft
    WF->>WF: Code: write the reply
    WF-->>Desk: The note, the codes and the proposal
```

## Set it up

- A model on the Reasoning tier for the call reader.
- The company's support system, connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml). The call reader holds the six read tools listed under `model_agents`; the workflow also calls `save_call_note`.
- A tool approval policy that auto-approves `save_call_note`, which only writes a draft.
- A guardrail profile for the call reader.
- The Contacts desk, if you want to meet the agent through a screen.

Build the call reader from [`instructions.md`](instructions.md), publish it, then import [`workflow.canvas.yaml`](workflow.canvas.yaml) and put the published agent's id in its agent step. [`workflow/README.md`](workflow/README.md) gives every step, the code and how to build it by hand, and [`workflow.yaml`](workflow.yaml) the trigger, the form and what to check once it is built.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`. The two calls of [`sample-data/`](sample-data/) are the first two below.

- `CALL-4301`: two boxes short on ORD-4512; the commitment has its follow-up recorded. Proposal: note ready to check.
- `CALL-4306`: cracked gate valves; four commitments, three with no follow-up recorded, and replacement valves promised with no record behind them. Proposal: a control point first.
- `CALL-4302`: a call back promised with no follow-up recorded. Proposal: a follow-up to record first.
- `CALL-4303`: the identity checked after an account detail, and a delivery charge refund promised with no request. Proposal: a control point first.
- `CALL-4304`: the ticket's order is not the order the call names. Proposal: the records disagree.
- `CALL-4305`: a part not recorded and a third party on the line. Proposal: the rules do not cover it.
- `CALL-4399`: the system holds no such call. The run stops and nothing is saved.

`POST /admin/simulate/call-ended` makes a new call end, numbered from `CALL-4370`. Everyone and everything in the simulated company is simulated.

## Tests

[`tests.yaml`](tests.yaml) gives each call with its right finding, the look-ups a right run makes and what must not appear. Run each five times on your cluster. [`workflow/README.md`](workflow/README.md) says which tests the workflow answers and what the local test of its steps checks.

## Where it stops for a person

The adviser who took the call checks the note, settles the codes and records the note and any follow-up on the ticket. A promise of money or goods with no record behind it is a control point; the refunds and credits officer decides any refund. Where the ticket's order and the call's differ, the adviser settles it. A third party on the call goes to the customer service lead. The agent decides nothing, names and scores no adviser, reads no mood and changes nothing.

The contacts desk ([`../../desks/contacts/`](../../desks/contacts/)) still shows the earlier form of this agent's note; it waits for the desk to be rebuilt for the model-led note.
