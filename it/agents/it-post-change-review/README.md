# IT Post-Change Review

Reads a made change against the post-change rules IT-PC-1 to IT-PC-5, once the 3 days after its work have ended, one row for each rule, so that the change manager decides how to close it from a complete picture: whether the work started and ended inside its planned time, whether the service stopped no longer than the request said, whether the service was checked after the work and works, whether the change was backed out, and whether an incident on its configuration items began in the 3 days after the work, each with the sentence of the company's service desk system. It closes nothing and opens no problem record.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk tool, when the 3 days after a made change's work end |
| How people meet it | Work Room, Automations, with the form; the change manager reads the result |
| Reads from | The company's service desk system: the change as made, the check after the work and the incidents on its configuration items, with the system's measure of each rule, in one read |
| Changes | Saves a draft post-change review. The change is unchanged; nothing is closed or reopened, and no problem record is opened. |

## What it does

- Reads the made change, every time. One read gives the change as made (the planned time, the outage the request gave, when the work started and ended, how long the service stopped, whether it was backed out, the check after the work) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, IT-PC-1 to IT-PC-5, with the system's sentence and its standing as the mark: met, not met or rules silent. It works out no time, no count of minutes and no incident of its own.
- Marks work that ends exactly at the planned end as keeping to it, and an incident that began exactly 3 days after the work as within the 3 days, each with the system's sentence that says so.
- Marks a change that was backed out, that ran past its planned time or its outage, or that has no check after the work as not met.
- Marks the planned time of an emergency change raised after its work as a case the rules hold nothing for, and never as met or not met.
- Saves the post-change review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close, reopen or change a change, or open a problem record.
- Close a change on behalf of the change manager.
- Say whether a change caused an incident, or call a change a success or a failure.
- Review a change not yet made, or one whose 3 days after the work have not ended; the system says so and nothing is saved.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the service desk system's fields and sentences.
- The company's service desk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft post-change review. For the change manager. Not issued.", a five-column table (#, Rule, What the change shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Post-Change Review".
- **The form.** One field, "Change": the change's id.
- **What else starts it.** A webhook. When the 3 days after a made change's work end in the service desk tool, the arrival `change-review-due` calls the workflow's webhook with the change's id. On the simulated company, `POST /admin/simulate/change-review-due` makes one arrive, numbered from `CHG-7801`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `CHG-7201`: The file server antivirus engine update, which ended exactly at its planned end, with a backup incident the next day on another server of the same service: every rule met. Proposal: for the change manager, close it as made to plan.
- `CHG-7202`: The ERP server operating system patch, which ended 35 minutes after its planned end with the ERP down for 1 hour and 5 minutes: IT-PC-1 and IT-PC-2 not met. Proposal: for the change manager, review it with the implementer before closing.
- `CHG-7203`: The field service app's new job sheet fields, followed by an incident on the same back end exactly 3 days after the work: IT-PC-5 not met. Proposal: for the change manager, review it with the implementer before closing.
- `CHG-7204`: The print server driver update, backed out when the warehouse label printers printed blank labels: IT-PC-4 not met. Proposal: for the change manager, review it with the implementer before closing.
- `CHG-7205`: The warehouse handheld network firmware, with no check of the service after the work on file: IT-PC-3 not met. Proposal: for the change manager, review it with the implementer before closing.
- `CHG-7206`: The remote access gateway block, an emergency change raised after the work: IT-PC-1 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `CHG-7299`: the system holds no such change. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The change manager decides how to close the change and whether a problem record is opened. The IT manager decides where the post-change rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
