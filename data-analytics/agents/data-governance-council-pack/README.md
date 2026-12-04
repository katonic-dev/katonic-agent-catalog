# Data Governance Council Pack

Reads a monthly council pack with the agenda items the governance office logged, each reporting on a quality incident, a quality scorecard, a policy exception, an access review or a lineage check, and lists against the rules DT-GC-1 to DT-GC-4 each decision carried over from an earlier pack, each new decision needed and each item for noting, each with the sentence of the company's data catalogue. It decides no item and sends no pack.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The data catalogue, when the governance office drafts the month's council pack |
| How people meet it | Work Room, Automations, with the form; the chief data officer reads the result |
| Reads from | The company's data catalogue: the council pack as drafted, with each agenda item, the record it reports on, its owner, the decision asked or on file and the earlier packs it was in, in one read |
| Changes | Saves a draft council pack. Every agenda item and every record it reports on is unchanged; nothing is decided or sent. |

## What it does

- Reads the council pack, every time. One read gives the pack as drafted (its month and items) and what the system worked out: one standing and one sentence for each agenda item.
- Writes one row for each, carried over first, then decisions needed, then items for noting, with the system's sentence and its standing as the mark.
- Names the earlier pack of each decision carried over.
- Gives the decision asked, or the decision on file, word for word.
- Names the record each item reports on and its owner.
- Saves the council pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Decide an agenda item.
- Send the pack to the council.
- Say what the council should decide.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the data catalogue's fields and sentences.
- The company's data catalogue, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft data governance council pack. For the chief data officer. Not sent.", a five-column table (#, Agenda item, What it reports and the decision asked, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Data Governance Council Pack".
- **The form.** One field, "Council pack": the council pack's id.
- **What else starts it.** A webhook. When the governance office drafts the month's council pack in the data catalogue, the arrival `council-pack` calls the workflow's webhook with the council pack's id. On the simulated company, `POST /admin/simulate/council-pack` makes one arrive, numbered from `DTGC-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTGC-201`: November's pack: a stock decision still open from October, a retention exception and a lineage owner to name. Proposal: for the chief data officer, put each decision carried over to the council first, then each new one.
- `DTGC-202`: October's pack: a new decision on the stock system, and one already agreed. Proposal: for the chief data officer, put each decision needed to the council.
- `DTGC-203`: September's pack: a scorecard on target and a closed recertification. Proposal: for the chief data officer, send the pack to the council for noting.
- `DTGC-499`: the system holds no such council pack. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The chief data officer and the council decide each item, and the chief data officer sends the pack. The agent decides nothing, writes to no one and changes nothing.
