# Detection Rule Draft

Drafts a detection rule from a passage of a threat report, so that the detection engineer reviews a complete draft: the technique a model reads from the passage, the log field and the value the passage names, the rule the system drafts on that field's log source, one test case it must match and one it must not, and the rules already tagged with the technique, each in the sentence of the company's security monitoring system. It deploys nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a detection rule is asked for |
| How people meet it | Work Room, Automations, with the form; the detection engineer reads the result |
| Reads from | The company's security monitoring system: a rule request's question (the passage, the company's techniques and the log schema), then the request with the model's picks measured, the rule and its test cases drafted and the existing rules named, in two reads |
| Changes | Saves a draft detection rule draft. The rule request and the detection rules are unchanged; no rule is deployed. |

## What it does

- Reads the rule request's question, every time: the passage of the threat report, and two closed lists.
- Has a model pick the technique and the log field, with the value the passage names. The model writes nothing else.
- Reads the request with the picks measured, and writes one row for each rule, SE-DD-1 to SE-DD-5, with the system's sentence and its standing as the mark.
- Gives the draft rule with its log source, field, value and technique tag, and two test cases.
- Names every rule already tagged with the technique, with whether it is switched on.
- Saves the detection rule draft as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Deploy a rule, switch one on or off, or change an existing rule.
- Run a test or say a rule works.
- Write a rule where a pick is not settled.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security monitoring system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Detection rule draft. For the detection engineer. Not deployed.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Detection Rule Draft".
- **The form.** One field, "Rule request": the rule request's id.
- **What else starts it.** A webhook. When a detection rule is asked for, the arrival `rule-requested` calls the workflow's webhook with the rule request's id. On the simulated company, `POST /admin/simulate/rule-requested` makes one arrive, numbered from `SEDQ-9991`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEDQ-9901`: A passage on a scheduled task named SysHealthCheck, a technique with no rule yet. Proposal: for the detection engineer, review the draft rule and its test cases, and decide whether to deploy it.
- `SEDQ-9902`: A passage on mail forwarded to an outside address, which SEDR-20 already watches for. Proposal: for the detection engineer, compare the draft with the existing rules before deciding on it.
- `SEDQ-9903`: A passage on an application service that starts a command shell; the existing rule is switched off. Proposal: for the detection engineer, compare the draft with the existing rules before deciding on it.
- `SEDQ-9899`: the system holds no such rule request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The detection engineer reads the draft against the passage, compares it with the existing rules, tests it and decides whether it is deployed. The agent decides nothing, writes to no one and changes nothing.
