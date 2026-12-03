# Disconnection Review

For an account proposed for disconnection for arrears, sets the proposal against the protection rules, rule by rule, so that the credit manager sees at once whether the customer is protected: life support, a payment arrangement kept, a dispute open on the arrears, and whether the notices went in time. Each standing and each count of days comes from the utility's customer system. It flags a protected customer. It disconnects nobody and sends no notice.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | An account being proposed for disconnection, or a member of the credit team |
| How people meet it | Work Room, Automations, or a call from the customer system |
| Reads from | The utility's customer system: the proposal with each protection rule measured, in one read |
| Changes | Saves a draft review. The draft disconnects nobody and leaves the proposal as it was |

## What it does

- Reads the proposal, every time. One read gives the proposal as made (the account holder, the premises, the arrears, the notices, the proposed date, life support, any arrangement and any dispute) and one measure for each protection rule, DR-1 to DR-4, with a standing and a sentence.
- Writes one row for each rule. The mark is the system's standing: clear, protected, notice short or cannot be told.
- Flags a protected customer: life support, an arrangement kept, or a dispute open. A broken arrangement or a closed dispute protects nothing, as the system says.
- Flags notices that fall short of 14 days before the proposed date, with the system's count of days.
- Where the life support register has not answered, says it cannot be told and names it as the record to settle first.
- Saves the review as a draft, and says it was saved only if the system's reply says so.

## What it does not do

- Disconnect or reconnect a supply, send a notice, or change an account, an arrangement, a dispute or a register.
- Say that a disconnection may go ahead, or assume an answer the register has not given.

## What you set up

- No model: the workflow has no model step.
- The utility's customer system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

## Try it

Against the simulated utility at its starting data, started with `UTILITY_TODAY=2026-11-30`:

- `DCN-4101`, Harlan Petch: every rule clear; his payment arrangement is broken and protects nothing. Proposal: no protection found.
- `DCN-4102`, Wenna Coyle: the premises is registered for life support, DR-1. Proposal: a protected customer.
- `DCN-4103`, Olan Breck: a dispute on the arrears is open, DR-3. Proposal: a protected customer.
- `DCN-4104`, Petra Lusk: the final notice went 11 days before the proposed date, DR-4. Proposal: the notice falls short.
- `DCN-4105`, Ansel Moye: the life support register has not answered, DR-1. Proposal: a record to settle first.
- `DCN-4199`: the system holds no such proposal. The run ends at its read, and nothing is saved.

Everyone and everything in the simulated utility is simulated.

## Where it stops for a person

The credit manager decides whether a disconnection goes ahead and has the register's answer settled. The agent decides nothing and changes nothing.
