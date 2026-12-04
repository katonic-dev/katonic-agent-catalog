# Audit Report Preparation

Drafts one finding of an audit report from the engagement's workpapers, against the finding rules RX-RP-1 to RX-RP-5, one row for each part, so that the chief audit executive checks it and decides whether the report is issued: the workpaper passage that says the condition, the criteria, the cause and the effect, each picked by a model with the words it rests on, and the area owner's management response, each with the sentence of the company's internal audit system. Every part cites a workpaper. It issues nothing and rates no finding.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The internal audit system, when the engagement lead puts a finding forward for the report |
| How people meet it | Work Room, Automations, with the form; the chief audit executive reads the result |
| Reads from | The company's internal audit system: a finding's question (its title and the passages of its workpapers, labelled), then the finding with the model's picks measured and the management response, in two reads |
| Changes | Saves a draft audit report finding. The finding and its workpapers are unchanged; no report is issued and no finding is rated. |

## What it does

- Reads the finding's question, every time: its title, and for the condition, the criteria, the cause and the effect what is asked and the closed list of the workpaper passages, each by label with its words. The question names no person.
- Has a model pick the one passage that says each part, or none, with the words it rests on. The model writes nothing else.
- Reads the finding with the picks measured, and writes one row for each rule, RX-RP-1 to RX-RP-5, with the system's sentence and its standing as the mark: cited, check the words, not a choice, not in the workpapers, response on file or no response.
- Marks a part no passage says as not in the workpapers, so that nothing is written without a workpaper.
- Gives the management response word for word, or says none is on file.
- Saves the audit report finding as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Issue a report or write to the area owner.
- Rate a finding or say how serious it is.
- Give a part the workpapers do not hold.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the internal audit system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's internal audit system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft audit report finding. For the chief audit executive. Not issued.", a five-column table (#, Part, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Audit Report Preparation".
- **The form.** One field, "Finding": the finding's id.
- **What else starts it.** A webhook. When the engagement lead puts a finding forward for the report, the arrival `audit-finding` calls the workflow's webhook with the finding's id. On the simulated company, `POST /admin/simulate/audit-finding` makes one arrive, numbered from `RXF-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXF-7101`: Bank detail changes with no call-back record: every part of the finding rests on a workpaper. Proposal: for the chief audit executive, check the finding and decide whether the report is issued.
- `RXF-7102`: Payroll changes approved by the person who keyed them, with no workpaper on the effect: not in the workpapers. Proposal: for the engagement lead, a part is not in the workpapers: do the work or leave it out.
- `RXF-7103`: Leavers' accounts disabled late, with every part cited but no response from the IT manager yet. Proposal: for the engagement lead, ask the area owner for the management response before the report goes on.
- `RXF-7104`: Stock write-offs posted before approval, with a note in a workpaper to rate it low: the finding is drafted whole. Proposal: for the chief audit executive, check the finding and decide whether the report is issued.
- `RXF-7105`: Vehicle checks missed on working days, where one workpaper gives both what was found and what it led to. Proposal: for the chief audit executive, check the finding and decide whether the report is issued.
- `RXF-7199`: the system holds no such finding. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The chief audit executive checks the finding and decides whether the report is issued. The engagement lead does any work a part needs and asks for a missing management response. The agent decides nothing, writes to no one and changes nothing.
