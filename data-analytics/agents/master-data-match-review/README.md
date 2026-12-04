# Master Data Match Review

Reads the candidate match pairs of the master data hub for customers, suppliers or products, the golden records of each pair and the field weights of the entity, and prepares against the rules DT-MM-1 to DT-MM-4 a proposal for each pair: merge at a score of 80 or more, keep apart below 50, and unclear in between, with the fields that agree, differ or are empty on one side, each with the sentence of the company's master data hub. It never merges.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The master data hub, when a match review of an entity's candidate pairs is opened |
| How people meet it | Work Room, Automations, with the form; the steward reads the result |
| Reads from | The company's master data hub: the match review as opened, with each candidate pair of the entity, the fields of its two golden records and the entity's field weights, scored, in one read |
| Changes | Saves a draft match proposal. Every record is unchanged; nothing is merged. |

## What it does

- Reads the match review, every time. One read gives the review as opened (its entity) and what the system worked out: one standing and one sentence for each candidate pair.
- Writes one row for each, in the system's order, with the system's sentence and its standing as the mark.
- Gives each pair its score and the fields that agree, differ or are empty on one side.
- Proposes a merge at 80 or more, keeping apart below 50, and names each pair in between as unclear.
- Saves the match proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Merge, split or change a record.
- Say which record is right or which to keep.
- Write to a record's owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the master data hub's fields and sentences.
- The company's master data hub, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft match proposal. For the master data steward. Not decided.", a five-column table (#, Pair, What the fields show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Master Data Match Review".
- **The form.** One field, "Match review": the match review's id.
- **What else starts it.** A webhook. When the master data hub opens a match review of an entity's candidate pairs, the arrival `match-review` calls the workflow's webhook with the match review's id. On the simulated company, `POST /admin/simulate/match-review` makes one arrive, numbered from `DTMB-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's data and analytics systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `DTMB-301`: Customers: one firm twice, one firm with two emails, two firms with similar names. Proposal: for the steward, look at each unclear pair, then merge or keep each pair.
- `DTMB-302`: Suppliers: the same tax number in two countries, and a firm whose name gained a word. Proposal: for the steward, look at each unclear pair, then merge or keep each pair.
- `DTMB-303`: Products: one bolt entered twice, and two widths of pallet wrap. Proposal: for the steward, merge or keep each pair from the proposals.
- `DTMB-499`: the system holds no such match review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The steward merges or keeps each pair. The agent decides nothing, writes to no one and changes nothing.
