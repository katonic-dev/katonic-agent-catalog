# Joiner Access and Device Pack

Reads a joiner request against the joiner rules IT-JN-1 to IT-JN-5, one row for each rule, so that the identity administrator decides from a complete picture: when the account may be made and that it stays disabled until the start date, the groups and software of the role profile with the seats free, the devices of the role profile from the stock not set aside for anyone else, extras the hiring manager asked for without an access request, and any earlier account of the same person, each with the sentence of the company's identity system. It makes nothing and gives nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The identity system, when HR's notice of a starter arrives |
| How people meet it | Work Room, Automations, with the form; the identity administrator reads the result |
| Reads from | The company's identity system: the joiner request as received, and the starter, the role profile, the stock and the seats with the system's measure of each rule, in one read |
| Changes | Saves a draft joiner pack. The joiner request is unchanged; no account is made or enabled, and nothing is given or issued. |

## What it does

- Reads the joiner request, every time. One read gives the request as received (the starter, the hiring manager, the account if one is made, the devices set aside, the extras asked, any earlier account) and what the system worked out: the groups, software and devices to give, and one standing and one sentence for each rule.
- Writes one row for each rule, IT-JN-1 to IT-JN-5, with the system's sentence and its standing as the mark: met, not met, missing, rules silent or does not apply. It works out no date and no count of working days.
- Marks an account made exactly 5 working days before the start date as keeping to the rule, with the system's sentence that says so.
- Marks an account enabled before the start date, and extras asked with no access request, as not met.
- Marks a device model with nothing free in stock as missing, and an earlier contractor account as a case the rules hold nothing for.
- Saves the joiner pack as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Make, enable or disable an account.
- Give a group or a software seat, or issue or set aside a device.
- Weigh what a starter should have beyond the role profile.
- Work out a date or a count of working days of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the identity system's fields and sentences.
- The company's identity system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft joiner pack. For the identity administrator and the IT asset manager. Not issued.", a five-column table (#, Rule, What the request shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Joiner Access and Device Pack".
- **The form.** One field, "Joiner request": the joiner request's id.
- **What else starts it.** A webhook. When HR's notice of a starter arrives in the identity system, the arrival `joiner-request` calls the workflow's webhook with the joiner request's id. On the simulated company, `POST /admin/simulate/joiner-request` makes one arrive, numbered from `JNR-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `JNR-6101`: A warehouse operative starting the next day, with the account made and disabled and a handheld scanner set aside: every rule met. Proposal: for the identity administrator, every rule met.
- `JNR-6102`: An IT support analyst whose account was made on time but is already enabled: IT-JN-1 not met. Proposal: for the identity administrator, put right what is not met before the start date.
- `JNR-6103`: A field technician whose account was made exactly 5 working days before the start date: IT-JN-1 met. Proposal: for the identity administrator, every rule met.
- `JNR-6104`: An account manager whose hiring manager asked for the finance share and the PDF editor beyond the sales role profile, with no access request: IT-JN-2 and IT-JN-3 not met. Proposal: for the identity administrator, put right what is not met before the start date.
- `JNR-6105`: A quality inspector whose role profile names the engineering laptop, with the only one in stock set aside for another starter: IT-JN-4 missing. Proposal: for the identity administrator, complete what is missing before the start date.
- `JNR-6106`: A driver who worked before as a contractor through an agency, whose contractor account is still in the directory: IT-JN-5 rules silent. Proposal: for the IT manager, the rules do not cover it.
- `JNR-6199`: the system holds no such joiner request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The identity administrator decides what is made and given, and the IT asset manager issues the devices. The IT manager decides where the joiner rules hold nothing. The agent decides nothing, writes to no one and changes nothing.
