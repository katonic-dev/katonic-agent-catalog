# Sensitive File Exposure Report

Reads one data scan of a file store and lists its exposed sensitive files, so that the data protection analyst sees each file with personal or payment records, or a confidential label, that a public link, an outside share or company-wide access exposes, with the sharing change and the label proposed to its owner, in the sentence of the company's access security system. It changes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Access security, when a data scan of a file store is in |
| How people meet it | Work Room, Automations, with the form; the data protection analyst reads the result |
| Reads from | The company's access security system: the scan as held, and each of its files measured for label, contents and sharing, in one read |
| Changes | Saves a draft file exposure report. The scan and its files are unchanged; no label, link or share is changed. |

## What it does

- Reads the scan, every time. One read gives the scan as held (its file store, the day it ran and its files) and what the system worked out: one standing and one sentence for each file.
- Writes one row for each file, the exposed ones first, with the system's sentence and its standing as the mark: public link, shared outside, open to everyone, label missing or in order.
- Proposes the sharing change for each exposed file, and names the owner it is proposed to, or the owner of the file store where the file has none.
- Proposes the label where a file's own is lower or missing, and holds exactly 10 personal records as restricted.
- Leaves a share with an approved partner, and the sharing of a file that is not sensitive, in order.
- Saves the file exposure report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Change a label, remove a link or remove a share.
- Open a file or list what is in it.
- Contact an owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the access security system's fields and sentences.
- The company's access security system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft file exposure report. For the data protection analyst. Nothing changed.", a five-column table (#, File, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Sensitive File Exposure Report".
- **The form.** One field, "File scan": the file scan's id.
- **What else starts it.** A webhook. When a data scan of a file store finishes, the arrival `file-scan` calls the workflow's webhook with the file scan's id. On the simulated company, `POST /admin/simulate/file-scan` makes one arrive, numbered from `SEFX-9991`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEFX-9901`: Finance share: bank details behind a public link, a payroll file open to everyone, a contact list with exactly 10 records. Proposal: for the data protection analyst, propose to the owner of each file marked public link that the link is removed, then the other changes.
- `SEFX-9902`: Sales site: a contact list with no owner behind a public link, an export shared with an unknown domain, a price list shared with the freight partner. Proposal: for the data protection analyst, propose to the owner of each file marked public link that the link is removed, then the other changes.
- `SEFX-9903`: Plant engineering share: confidential drawings shared with no one, and a rota everyone can open. Proposal: for the data protection analyst, file the scan: no sensitive file is exposed.
- `SEFX-9199`: the system holds no such file scan. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

Each owner decides, with the data protection analyst, whether a link or a share is removed and a label applied. The agent decides nothing, writes to no one and changes nothing.
