# Privilege Review Check

For a batch of documents collected for disclosure in a dispute, sets out each document with its author, recipients and date, and whether the company's legal system flags it for a lawyer's privilege review, with the reasons: a lawyer of the lawyer list is its author or a recipient, or it is marked privileged. A flagged document with a recipient outside is named as shared outside, with the domain. A flagged document already produced to the other side is named as a control point in a row of its own, as the record that holds it, accusing no one. It decides no privilege, releases no document and never names a document's contents.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A review batch collected, or the batch handed to the desk |
| How people meet it | A review batch: the Matters desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the batch with its matter, who collected it and when, each document's date, kind, title, author, header author, recipients, mark and earlier production, the lawyer list, and the system's measure of each privilege rule, in one read |
| Changes | Saves a draft check. The draft decides no privilege and releases no document |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the batch, every time. One read gives the batch as held and what the system worked out: the reasons for each document by each record, a standing and a sentence for each row, the rows by standing, and the proposal the rules give.
- Writes one row for each document, in the batch's order, with the system's author line, reasons and standing as the mark: flagged, shared outside, not flagged, control point, disagree or rules silent. It works out no flag and judges no row again.
- Names each reason a document is flagged: a lawyer is the author, a lawyer is a recipient, or it is marked privileged (with no lawyer, where there is none).
- Names a flagged document with a recipient outside the company and the lawyer list as shared outside, with the recipient's domain.
- Where the document's record and its header give a different author, gives the flags each way and chooses neither.
- Where a recipient is at a personal address, gives the address and marks it rules silent.
- Names a flagged document already produced to the other side in a row of its own, right after it, marked control point, and names no person as to blame and no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: no document flagged; documents to review for privilege; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Decide whether a document is privileged, or say that one is or is not.
- Release, withhold or produce a document.
- Say what a document says, quote from one or describe its contents.
- Mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run in its chat form. The check is a draft for disputes counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected with the two operations listed in [`agent.yaml`](agent.yaml) and no others: the read and the save.
- For the chat form, a model for the Reasoning tier. The workflow form has no model step.
- The Matters desk, which sends the batch's id, if you want to meet the agent through a screen.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The agent is built as the fixed steps of [`workflow/`](workflow/README.md): a Tool step reads, Code steps check the read and write the reply, a Tool step saves the draft. No model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word, on the Reasoning tier with the read and the save and no other tool.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_privilege_review_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft privilege review check. For disputes counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Document cell is never a dash) with one row for each measure, and a last line that starts "Proposal:".
5. The twelve tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Privilege Review Check".
- **The form.** One field, "Review batch": the batch's id.
- **What a run does.** It takes the message "Check review batch" with that id and "for privilege". It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply, word for word.
- **What else starts it.** A webhook. When a batch is collected, the arrival `review-batch-ready` calls the workflow's webhook with the batch's id. On the invented company, `POST /admin/simulate/review-batch-ready` makes one arrive, numbered from `PRV-4520`.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the arrival.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PRV-4501`: four documents with no lawyer and no mark, one sent to the other side's domain. Proposal: no document flagged.
- `PRV-4502`: an email by disputes counsel flagged; a memo marked privileged with no lawyer flagged; an email to the firm and to the claimant's buyer shared outside with dellow-construction.example; two documents not flagged. Proposal: documents to review for privilege.
- `PRV-4503`: an email to the firm flagged, then a control point: it was produced to the other side on 3 Nov 2026. Proposal: a control point first.
- `PRV-4504`: by the record the author is not a lawyer, by the header the author is disputes counsel: disagree. Proposal: the records disagree.
- `PRV-4505`: an email to a personal address: rules silent. Proposal: the rules do not cover it.
- `PRV-4506`: the system's sentence that the batch is still being collected, and nothing is saved.
- `PRV-4599`: the system holds no such batch. Two sentences, and nothing is saved.

Everyone and everything in the invented company is invented. Nothing here is legal advice.

## Where it stops for a person

Disputes counsel decides each document's privilege and whether any document is released, settles two records that disagree, decides how a document sent to a personal address is treated, and decides what is done about a flagged document already produced. The agent decides nothing, judges no one and changes nothing.
