# Macro and Template Audit

For one set of reply templates, reads every template so that the service quality lead starts from a complete audit: each policy value the template quotes against the value in force, and its last review against the 180 days allowed, each with the support system's sentence. A template that quotes a policy the list does not hold, or has no review recorded, cannot be told. It changes no template.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The service quality lead or the knowledge base owner, with the template set to audit |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the template set with every template rule worked out, in one read |
| Changes | Saves a draft template audit. The draft changes no template |

## What it does

- Reads the set, every time. One read gives what the support system worked out for each template, with a standing and a sentence.
- Writes one row for each template, with the system's sentence and its standing as the mark: current, out of date, review due or cannot tell. It works out no count of days of its own.
- Marks a template out of date only where a value it quotes differs from the one in force, not because the policy changed after its last review.
- Gives a template reviewed exactly 180 days before as current, and one reviewed 181 days before as review due.
- Says a template that quotes a policy the list does not hold, or has no review recorded, cannot be told.
- Saves the audit as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every template current; the reviews due; the out of date templates first; or the templates that cannot be told first.

## What it does not do

- Change, publish, retire or rewrite a template.
- Write new wording for a template, or send one to a customer.
- Give a policy value the records do not hold.
- Judge the person who wrote or reviewed a template.

## What you set up

- No model: the workflow has no model step.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The workflow has no model step: the support system's read gives every check, figure and sentence the reply needs, and code writes the reply in the shape [`instructions.md`](instructions.md) sets. A set the support system does not hold ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Macro and Template Audit".
- **The form.** One field, "Template set": the id of the set to audit.
- **What else starts it.** Nothing else.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- TPS-4951: TPL-4901 quotes a refund window of 30 days, and 28 days is in force. Proposal: the out of date templates first.
- TPS-4952: TPL-4911 reviewed exactly 180 days before, current; TPL-4912 181 days before, review due. Proposal: the reviews due.
- TPS-4953: TPL-4922 quotes a policy the list does not hold. Proposal: the templates that cannot be told first.
- TPS-4954: TPL-4932 quotes a value changed after its last review, and quotes the new one, so it is current. Proposal: every template current.
- TPS-4955: TPL-4942 has no review recorded. Proposal: the templates that cannot be told first.
- TPS-4999: the support system holds no such set. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The service quality lead decides each change to a template, and has a policy added to the list or a review recorded where one is missing. The agent decides nothing, judges no one and changes nothing.
