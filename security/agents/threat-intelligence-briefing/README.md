# Threat Intelligence Briefing

Drafts the weekly threat intelligence briefing, so that the threat intelligence analyst issues it from a complete picture: for each of the week's three stored reports, the technique a model reads from it, whether that technique is in one of the company's threat profiles and with what priority, and the detection rules tagged with it; then the points for the briefing, the high priority ones first, each citing its report, each in the sentence of the company's security monitoring system. It never issues a briefing or changes a rule.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a week of intelligence reports is closed |
| How people meet it | Work Room, Automations, with the form; the threat intelligence analyst reads the result |
| Reads from | The company's security monitoring system: a briefing's question (the week's three reports and the company's list of techniques), then the briefing with the model's picks measured against the threat profiles and the detection rules, in two reads |
| Changes | Saves a draft threat briefing. The briefing's reports are unchanged; no briefing is issued and no rule is changed. |

## What it does

- Reads the briefing's question, every time: the three reports of the week, and the company's list of techniques.
- Has a model pick the technique each report describes, or none, with the words of the report it rests on. The model writes nothing else.
- Reads the briefing with the picks measured, and writes one row for each rule, SE-TB-1 to SE-TB-4, with the system's sentence and its standing as the mark.
- Says for each report whether its technique is in a threat profile, with the priority, and names the detection rules switched on for it.
- Lists the points for the briefing in order of priority, each citing its report.
- Saves the threat briefing as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Issue the briefing or send it to anyone.
- Change, switch on or write a detection rule.
- Add a point or a claim that no report makes.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security monitoring system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Threat intelligence briefing, draft. For the threat intelligence analyst. Not issued.", a five-column table (#, Report, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Threat Intelligence Briefing".
- **The form.** One field, "Briefing": the briefing's id.
- **What else starts it.** A webhook. When a week of intelligence reports is closed, the arrival `intelligence-week-closed` calls the workflow's webhook with the briefing's id. On the simulated company, `POST /admin/simulate/intelligence-week-closed` makes one arrive, numbered from `SEBF-9891`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEBF-9801`: A week with a macro attachment report, a mail forwarding report and a report on a satellite terminal. Proposal: for the threat intelligence analyst, review the points and issue the briefing.
- `SEBF-9802`: A week with log clearing, a cloud access key and a command shell from a service. Proposal: for the threat intelligence analyst, review the points and issue the briefing.
- `SEBF-9803`: A week with password attempts across accounts, a contractor copying files out and a ransom group. Proposal: for the threat intelligence analyst, review the points and issue the briefing.
- `SEBF-9799`: the system holds no such briefing. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The threat intelligence analyst reads each report against its pick, edits the briefing and issues it. The agent decides nothing, writes to no one and changes nothing.
