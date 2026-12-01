# Dispute File Summary

For a dispute matter, sets out from its file alone the claim, the issues the pleadings name, each deadline the orders set with the days the company's legal system works out, the next hearing, each letter of the other side that waits for a reply, and any document marked privileged that the correspondence log shows as sent outside, so that disputes counsel starts from a complete picture of the file. A privileged document sent outside is named as a control point in a row of its own, as the record that holds it, accusing no one. It gives no view on the merits, files nothing and writes to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A document added to a dispute file, or the matter handed to the desk |
| How people meet it | A dispute file: the Matters desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the matter with its parties, forum, responsible lawyer and firm, its issues, its file and its correspondence log, and the system's measure of each dispute file rule, in one read |
| Changes | Saves a draft summary. The draft files nothing and changes nothing on the matter |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the dispute, every time. One read gives the matter as held and what the system worked out: a standing, a sentence and a document for each row, the rows by standing, and the proposal the rules give.
- Writes one row for each measure, in the order of the table, with the system's sentence and its standing as the mark: listed, on track, due soon, missed, done, other side, awaiting reply, nothing found, control point, disagree or rules silent. It works out no date and no count of days, and judges no row again.
- Marks a deadline for the company exactly 14 days ahead due soon, not on track, with the system's sentence.
- Lists a deadline for the other side for information, marked other side.
- Names each letter of the other side that asks for a reply and has none, with the days since it was received.
- Where two documents of the file give a different date for the same hearing, gives each date after the document that gives it and chooses neither.
- Where a direction gives no date, gives its words and marks it rules silent.
- Names a document marked privileged that the correspondence log shows as sent outside in a row of its own, marked control point, and names no person as to blame and no motive. It says nothing of what the document says.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: the file is in order; deadlines due soon; a deadline missed; open points to answer; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Give a view on the merits of a dispute, say who will win or what a claim is worth, or advise on a next step.
- File a document, or write to a court, a tribunal, a firm or the other side.
- Say what a privileged document says.
- Work out a date or a count of days of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The summary is a draft for disputes counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Matters desk, which sends the matter's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft. No model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_dispute_file_summary` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft dispute file summary. For disputes counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Item cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
5. The thirteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Dispute File Summary".
- **The form.** One field, "Matter": the matter's id.
- **What a run does.** It takes the message "Summarise the dispute file" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When a document is added to a dispute file, the arrival `dispute-document` calls the workflow's webhook with the matter's id. On the invented company, `POST /admin/simulate/dispute-document` adds a letter to MAT-4401's file.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `MAT-4401`: the reply to the defence done on 29 Jul 2026; the disclosure list on track, 21 days ahead; the trial on 3 Mar 2027, 93 days ahead. Proposal: the file is in order.
- `MAT-4402`: the witness statements due 14 Dec 2026, exactly 14 days ahead: due soon. Proposal: deadlines due soon.
- `MAT-4403`: the defence due 27 Nov 2026, 3 days past, missed; the letter of 10 Nov 2026 asking for the site diaries awaiting reply for 20 days. Proposal: a deadline missed.
- `MAT-4404`: a memo marked privileged logged as sent to the other side's lawyers on 2 Nov 2026: a control point. Proposal: a control point first.
- `MAT-4405`: the hearing on 15 Feb 2027 by the tribunal's order and on 22 Feb 2027 by its letter: disagree. Proposal: the records disagree.
- `MAT-4406`: further information "within a reasonable time": rules silent. Proposal: the rules do not cover it.
- `MAT-4411`: the system's sentence that it is an advisory matter, and nothing is saved.
- `MAT-4499`: the system holds no such matter. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented. Nothing here is legal advice.

## Where it stops for a person

Disputes counsel, the responsible lawyer of the dispute, decides the next steps, settles two documents that disagree, decides how a direction with no date is followed, and decides what is done about a privileged document sent outside. The agent decides nothing, judges no one and changes nothing.
