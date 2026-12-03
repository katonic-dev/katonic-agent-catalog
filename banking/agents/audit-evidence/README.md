# Audit Evidence

For a control test, it collects the evidence the test plan names from tickets, change records, access reviews and recovery tests, and lists what it found, what is missing and the exceptions. It gives no conclusion: the auditor concludes.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock: each audit cycle it runs once for each open control test. Staff can also start a run for one control test |
| How people meet it | Through the bank's own system: the evidence pack goes to the auditor |
| Reads from | The bank's audit system: control tests, tickets, change records, access reviews and recovery tests |
| Changes | Nothing in the bank's records. It saves an evidence pack as a draft |
| Website page | [katonic.ai/use-cases/banking-audit-evidence-agent](https://www.katonic.ai/use-cases/banking-audit-evidence-agent) |

## What it does

- Reads the control test: the policy clause, the period, the systems in scope and the numbered evidence plan.
- Reads, for the systems in scope, the access reviews, the sampled change records, the recovery tests and every ticket, each in one call.
- For each plan item, finds the record the plan names by a fixed rule and cites its id.
- Lists each item as found or missing. For a missing item it writes what it searched, then gives each ticket that bears on it whole, without counting it as evidence.
- Lists the exceptions the records show, with record ids: a missing record, a missing rollback plan, a missing approver, an exemption from multi-factor sign-in, a recovery time over its target.
- Saves the pack as a draft and says it was saved only if the system's reply says so.

## What it does not do

- Conclude whether a control works, or mark a test passed or failed. The auditor concludes.
- Change a record, a ticket, a change record or a test status.
- Fill a gap, or count a record from another period or another system as evidence.
- Send anything. The pack reaches the auditor through the bank's own system.
- Work through several tests in one run, or answer a question after the pack. A workflow does one job on one message: an audit cycle is one run for each test.

## What you set up

- The bank's audit system, connected as an imported API, with the six operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- No model: the workflow has no model step.
- A clock for each open control test of the audit cycle, if you want it to run by itself. Staff also start it for one test from Work Room, Automations.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

## Try it

Against the simulated bank at its starting data (bank date 2026-11-24). Reset the audit system before each try, because each one saves a draft:

- `CTL-1001`: access reviews, quarterly, three systems. Eleven of twelve exist. The review of payments-hub for 2026-Q2 is missing, and ticket TKT-3003 says it was postponed.
- `CTL-1002`: change control on five sampled changes. CHG-2203 has no rollback plan. CHG-2204 has no named approver, and the open ticket TKT-3012 says no approval has been recorded yet.
- `CTL-1003`: yearly recovery tests on four systems. The card-platform test is 14 months old. The payments-hub test took 4.5 hours against a 4 hour target.
- `CTL-1004`: multi-factor sign-in. Two service accounts are exempt: svc-recon-batch and svc-card-feed, each with a ticket and no end date.

Everyone and everything in the simulated bank is simulated.

## Where it stops for a person

The auditor reads the pack and concludes whether the control works, and decides whether an exception matters. The agent gives no conclusion.
