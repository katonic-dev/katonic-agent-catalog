# Containment Request Preparation

Reads one containment ask and prepares the request to isolate a host or disable an account, so that the approver decides on one page: the target, what it is and who owns it, the evidence the case holds, the justification in the alert's own words, and who approves by the target's criticality, in the sentence of the company's security monitoring system. It never executes the action.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when an analyst records a containment ask on a case |
| How people meet it | Work Room, Automations, with the form; the approver named in the request reads the result |
| Reads from | The company's security monitoring system: the ask as held, and each containment rule checked on it with its case, alert and target, in one read |
| Changes | Saves a draft containment request. The ask, the case and the target are unchanged; no host is isolated and no account is disabled. |

## What it does

- Reads the ask, every time. One read gives the ask as held (its case, its target, the action asked and who asked) and what the system worked out: one standing and one sentence for each rule, and the request.
- Writes one row for each rule, in order, with the system's sentence and its standing as the mark: ready or not ready.
- Names each piece of evidence on the case, and holds exactly two pieces as enough.
- Gives the justification in the alert's words, with its rule and technique.
- Names the approver by the target's criticality, and the owner who is told once the approver has decided.
- Saves the containment request as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Isolate a host or disable an account.
- Send, approve or refuse a request.
- Prepare a request for a target that is not on the case's alert or has no owner.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft containment request. For the security operations lead. Nothing contained.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Containment Request Preparation".
- **The form.** One field, "Containment ask": the containment ask's id.
- **What else starts it.** A webhook. When an analyst asks that a host is isolated or an account disabled, the arrival `containment-asked` calls the workflow's webhook with the containment ask's id. On the simulated company, `POST /admin/simulate/containment-asked` makes one arrive, numbered from `SECQ-9891`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SECQ-9801`: A workstation with a password-reading tool: three pieces of evidence, a known owner. Proposal: for the security operations lead, send the request to the approver named, who approves or refuses it.
- `SECQ-9802`: A service account with no owner, not named on the alert the case holds. Proposal: for the security operations lead, complete what is marked not ready before any request goes to an approver.
- `SECQ-9803`: A finance account after a phishing click: exactly two pieces of evidence. Proposal: for the security operations lead, send the request to the approver named, who approves or refuses it.
- `SECQ-9199`: the system holds no such containment ask. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The approver named approves or refuses the request, and IT carries out an approved one. The agent decides nothing, writes to no one and changes nothing.
