# Council Meeting Paper Preparation

Reads an agenda item's file and drafts the committee paper in the council's format, so that the committee clerk sees a paper in the right order with every council paper rule CP-1 to CP-7 measured: the decisions asked for against the committee's powers, the financial, legal and equality implications, the key decision and the forward plan, any exempt information and the day by which the paper must be published. It lists what the report author must still add. It publishes nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | A report author or the committee clerk asking for the paper of an agenda item |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's council system: the item's file and every paper rule measured, in one read |
| Changes | Saves a draft paper. The draft publishes nothing and leaves the item as it was |

## What it does

- Reads the agenda item, every time. One read gives the report author's file (title, committee, meeting date, purpose, background, the decisions asked for, cost, budget line, sign-offs, equality assessment, forward plan date, exempt part, consultation, background papers) and what the system worked out: the meeting date written out, the decisions as one sentence, one standing and one sentence for each rule CP-1 to CP-7, and what the report author must add.
- Writes the twelve sections of the council's format as rows: title and meeting, purpose, decisions asked for (CP-1), background, financial (CP-2), legal (CP-3) and equality (CP-4) implications, consultation, key decision and forward plan (CP-5), exempt information (CP-6), publication (CP-7) and background papers. A section that answers a rule gives the system's sentence and its standing as the mark: met, not met, missing, cannot tell or does not apply.
- Names a decision of a kind the committee may not take, such as setting a fee, which is reserved to Full Council, and does not rewrite it.
- Gives the day by which the paper must be published, 5 clear working days before the meeting, as the system works it out; where the item has no meeting date, says it cannot tell.
- Lists, as numbered items for the report author, a missing sign-off, equality assessment or exempt paragraph.
- Saves the paper as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: ready to publish; back to the report author; a rule is not met; or the file cannot settle a rule.

## What it does not do

- Publish a paper, put an item on an agenda, or change the item's file.
- Write a sign-off, an equality assessment or an exempt paragraph the file does not hold.
- Work out a date or a count of days of its own, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step.
- The authority's council system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_council_paper`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Council Meeting Paper Preparation". One field, "Agenda item": the item's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft council paper. For the committee clerk. Not published.", a five-column table (#, Section, What the paper says, Source, Mark) with the twelve sections, the heading "For the report author" only where something is missing, and a last line that starts "Proposal:". Code writes it from the system's fields and sentences.
- **An item the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `AGI-4101`: the Harbour Walk lighting renewal for the Planning and Environment Committee on 17 Dec 2026. Every rule met or does not apply; publish by 9 Dec 2026. Proposal: ready to publish.
- `AGI-4102`: the Transport Committee is asked to adopt parking charges, a decision reserved to Full Council. CP-1 not met.
- `AGI-4103`: a youth club grant of USD 80,000.00 with no finance sign-off and no equality assessment. CP-2 and CP-4 missing; two items for the report author.
- `AGI-4104`: a fleet replacement of USD 1,200,000.00, a key decision on the forward plan 21 days before the meeting. CP-5 not met; the exempt appendix names paragraph 3, CP-6 met.
- `AGI-4105`: a conservation area appraisal with no meeting date. CP-7 cannot tell.
- `AGI-4199`: the system holds no such item. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The committee clerk decides whether and when the paper is published and how an item with a rule not met goes forward. The report author adds what is missing. The agent decides nothing and changes nothing.
