# IT Problem Record Proposal

Reads a problem candidate, a configuration item the service desk's trend scan flagged with the tickets it listed, against the problem rules IT-PB-1 to IT-PB-4, one row for each rule, so that the problem manager decides from a complete picture: whether 3 incidents on the item began within 30 days, whether one was a P1, whether a problem record is open on the item, and which changes on it ended in the 3 days before an incident, each with the sentence of the company's service desk system. It opens nothing and adds nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when its trend scan flags a configuration item |
| How people meet it | Work Room, Automations, with the form; the problem manager reads the result |
| Reads from | The company's service desk system: the problem candidate, its tickets, the problem records on the item and the changes made on it, with the system's measure of each rule, in one read |
| Changes | Saves a draft problem record proposal. The candidate and its tickets are unchanged; no problem record is opened, changed or closed, and no incident is added to one. |

## What it does

- Reads the problem candidate, every time. One read gives the candidate as flagged (the configuration item, when the trend scan flagged it, the tickets it listed) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-PB-1 to IT-PB-4, with the system's sentence and its standing as the mark: calls for a record, add to the open record, change to name, nothing called for or rules silent. It works out no count, no day and no time of its own.
- Marks incidents that began exactly 30 days apart as within 30 days, and a change whose work ended exactly 3 days before an incident as within the 3 days, each with the system's sentence that says so.
- Leaves a request and a duplicate out of the count, each named in the system's sentence.
- Proposes adding the incidents to a problem record already open on the item, never opening another beside it.
- Marks a count that reaches 3 only with an incident resolved with no fault found as a case the rules hold nothing for.
- Saves the problem record proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Open, change or close a problem record, or add an incident to one.
- Open a problem record on behalf of the problem manager.
- Say what caused an incident, or that a change caused one.
- Reopen a ticket.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft problem record proposal. For the problem manager. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Problem Record Proposal".
- **The form.** One field, "Problem candidate": the problem candidate's id.
- **What else starts it.** A webhook. When the trend scan of the service desk tool flags a configuration item, the arrival `problem-candidate` calls the workflow's webhook with the problem candidate's id. On the simulated company, `POST /admin/simulate/problem-candidate` makes one arrive, numbered from `PBC-4901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PBC-4401`: The warehouse management server, with three incidents in 25 days and a database maintenance change that ended exactly 3 days before one of them: open a problem record that names the change. Proposal: for the problem manager, open a problem record.
- `PBC-4402`: The directory servers, with three incidents exactly 30 days apart, an earlier problem record on them closed, and a patch that ended 4 days before one of the incidents: open a new problem record. Proposal: for the problem manager, open a problem record.
- `PBC-4403`: The ERP database, with three new incidents while a problem record on it is open: add them to the open record, not a new one. Proposal: for the problem manager, add the incidents to the open problem record.
- `PBC-4404`: The press shop control server, which stopped the press line once, as a P1: one P1 incident calls for a problem record. Proposal: for the problem manager, open a problem record.
- `PBC-4405`: The mail gateway, with two incidents, a duplicate ticket and a request: no problem record is called for. Proposal: for the problem manager, no problem record is called for.
- `PBC-4406`: The finishing line control server, where one of the three incidents was resolved with no fault found: IT-PB-1 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `PBC-4499`: the system holds no such problem candidate. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The problem manager decides whether a problem record is opened, or the incidents added to the open one, and which changes it names. The IT manager decides where the problem rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
