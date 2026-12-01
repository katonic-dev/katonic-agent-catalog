# Escalation Preparation

Each morning lists the open tickets that meet an escalation rule (age, repeat contact, a target passed, a promise overdue, a key account's complaint, words of legal action, reopening) with the records behind each, each with the company support system's sentence, for the customer service lead; or checks one ticket. A priority lowered by the ticket's own owner after its target passed is named as a control point in a row of its own, as the record that holds it, accusing no one. It escalates, reassigns and changes nothing: the customer service lead decides.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each day at 08:00 for the day's list, or a person by hand, for the day or for one ticket |
| How people meet it | An escalation check or the day's list: the Resolutions desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the escalation check of one ticket, or the day's list of every open ticket that meets a rule, with the system's measure of each escalation rule, in one read |
| Changes | Saves a draft, kept as ESC-<ticket> or ESC-<date>. The draft escalates nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the escalation check, every time. One read gives, for one ticket, a standing and a sentence for each check; for the day, the open tickets checked and one row for each open ticket that meets a rule, with every rule it meets; and the proposal the rules give.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: escalate, nothing found, listed, control point, disagree or rules silent. It works out no age, no count and no target, and judges no row again.
- Gives a ticket exactly 10 days old, and a resolution due on the company's date, as nothing found, with the system's sentences; exactly 3 contacts in the 7 days as escalate.
- Where a ticket and a call give a different time for the same promised update, gives each and chooses neither.
- Where a ticket waited on the customer, gives its age both ways and marks it rules silent.
- Names a priority lowered by the ticket's own owner after its target passed in a row of its own, marked control point, and names no person as to blame and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: escalate; nothing to escalate; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Escalate, reassign, reprioritise, reopen, merge or close a ticket, or change its owner.
- Write to a customer.
- Work out an age, a count of contacts or a target of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The list is a draft for the customer service lead. Run the tests on your own model before you rely on it.

## What you set up

- The company's support system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Resolutions desk, which sends the ticket's id or asks for the day's list, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft. No model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_escalation_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft escalation list. For the customer service lead. Not escalated.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Ticket or check cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Escalation Preparation".
- **The form.** One field, "Ticket (TKT-0000) or today": a ticket's id, or the word today for the day's list.
- **What a run does.** It takes the message "Check ... for escalation." with that value; the clock sends "Prepare the escalation list for today." Each is a message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A clock, every day at 08:00, for the list of the company's date.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TKT-4151`: opened 19 Nov 2026, 11 days; resolution due 29 Nov 2026 at 10:00, passed. Proposal: escalate.
- `TKT-4152`: opened 20 Nov 2026, exactly 10 days; two contacts; resolution due today, not passed. Proposal: nothing to escalate.
- `TKT-4153`: Easterby Housing Trust, a key account: three contacts in the 7 days, the resolution passed, CMP-4703 open and the Trade Disputes Service named. Proposal: escalate.
- `TKT-4154`: by the ticket the promised update was due 27 Nov 2026 at 12:00; by CALL-4354, 1 Dec 2026. Proposal: the records disagree.
- `TKT-4155`: 14 days in full, 5 without the 9 days waiting on the customer. Proposal: the rules do not cover it.
- `TKT-4156`: lowered from high to normal by its owner after the high target passed: a control point. Proposal: a control point first.
- The day's list: 39 open tickets checked; TKT-4125, TKT-4143, TKT-4144, TKT-4151, TKT-4153 to TKT-4157 and TKT-4162 listed. Proposal: the rules do not cover it.
- `TKT-4199`: the system holds no such ticket. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented.

## Where it stops for a person

The customer service lead decides each escalation and records the owner and the next step, settles a disagreement between a ticket and a call, rules on how a ticket's age counts where it waited on the customer, and looks at a priority lowered by its own owner. The agent decides nothing, judges no one and changes nothing.
