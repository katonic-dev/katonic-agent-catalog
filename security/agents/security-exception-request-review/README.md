# Security Exception Request Review

Reads one exception request and drafts a review memo, so that the head of information security sees the request checked rule by rule: whether the finding may have an exception at all, whether each compensating control claimed is an accepted one, whether the time asked for is within the limit for the severity score, whether it is a second renewal, and whether the asset's owner asks, with a proposed expiry date. It grants nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Exposure management, when an exception request is in |
| How people meet it | Work Room, Automations, with the form; the head of information security reads the result |
| Reads from | The company's exposure management system: the request as held, and each exception rule checked on it with a proposed expiry, in one read |
| Changes | Saves a draft exception review memo. The request and its finding are unchanged; no exception is granted or refused. |

## What it does

- Reads the request, every time. One read gives the request as held (its finding, who asks, the reason, the controls claimed and the expiry asked for) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, in order, with the system's sentence and its standing as the mark: met or not met.
- Names each accepted control, and quotes each claim that is not on the list of accepted controls.
- Holds a request for exactly the most days allowed as within the limit.
- Proposes the expiry date, the earlier of the date asked for and the limit, and none where the finding is known exploited.
- Saves the exception review memo as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Grant, refuse or extend an exception.
- Judge whether a control that is not on the list is good enough.
- Contact the requester.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the exposure management system's fields and sentences.
- The company's exposure management system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft exception review memo. For the head of information security. Nothing granted.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Exception Request Review".
- **The form.** One field, "Exception request": the exception request's id.
- **What else starts it.** A webhook. When an asset owner asks for an exception to fixing a finding, the arrival `exception-requested` calls the workflow's webhook with the exception request's id. On the simulated company, `POST /admin/simulate/exception-requested` makes one arrive, numbered from `SEXR-9491`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEXR-9401`: The scanner hub with no fixed version: two accepted controls, exactly the 90 days allowed. Proposal: for the head of information security, grant the exception to the proposed expiry date, or refuse it.
- `SEXR-9402`: The press line controller: one accepted control, one that is not on the list, and 180 days asked for. Proposal: for the head of information security, refuse the request or return it to the requester for each rule marked not met.
- `SEXR-9403`: The sales laptops: a known-exploited vulnerability, a second renewal, and not the owner asking. Proposal: for the head of information security, refuse the request or return it to the requester for each rule marked not met.
- `SEXR-9404`: The ERP report viewer: a first renewal, one accepted control, 120 days. Proposal: for the head of information security, grant the exception to the proposed expiry date, or refuse it.
- `SEXR-9199`: the system holds no such exception request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The head of information security grants or refuses the exception, and decides what to make of a control that is not on the list. The agent decides nothing, writes to no one and changes nothing.
