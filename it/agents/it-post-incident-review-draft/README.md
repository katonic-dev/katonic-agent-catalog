# IT Post-Incident Review Draft

Drafts the post-incident review of a major incident from the notes of its review meeting, against the review rules IT-PR-1 to IT-PR-4, one row for each rule, so that the major incident manager checks it and sends it: the meeting note that says what went well, the one that says what went badly and the one that says what is to be done, each picked by a model with the words of that note it rests on and no person named, and the working days since the incident was resolved against the 5 the IT policy allows, each with the sentence of the company's service desk system. It approves nothing and sends nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when the review meeting of a major incident has been held |
| How people meet it | Work Room, Automations, with the form; the major incident manager reads the result |
| Reads from | The company's service desk system: a post-incident review's question (its own words and the notes of its review meeting, numbered), then the review with the model's picks measured and its working days counted, in two reads |
| Changes | Saves a draft post-incident review. The review is unchanged; it is not written, not approved and not sent, and no one is written to. |

## What it does

- Reads the review's question, every time: the major incident's title and what happened, and for what went well, what went badly and the action what is asked and the closed list of the meeting notes, each by number with its words.
- Has a model pick the one meeting note that says each part, or none, with the words of that note the pick rests on. The model writes nothing else.
- Reads the review with the picks measured, and writes one row for each rule, IT-PR-1 to IT-PR-4, with the system's sentence and its standing as the mark: proposed, names a person, check the words, not a choice, none fits, met or missed.
- Turns back a pick whose words name a person, without giving the words, so that the review blames no one.
- Counts the working days from the day the incident was resolved to the day of the review, against the 5 working days of ITP-16.
- Saves the post-incident review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Name a person or say who was at fault.
- Approve the review or send it to anyone.
- Give something that went well, something that went badly or an action the meeting notes do not hold.
- Weigh whether an action is the right one.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft post-incident review. For the major incident manager. Not approved and not sent.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Post-Incident Review Draft".
- **The form.** One field, "Post-incident review": the post-incident review's id.
- **What else starts it.** A webhook. When the review meeting of a major incident has been held and its review is to be written, the arrival `review-meeting-held` calls the workflow's webhook with the post-incident review's id. On the simulated company, `POST /admin/simulate/review-meeting-held` makes one arrive, numbered from `PIR-5941`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `PIR-4201`: An ERP outage: a fast page, an out-of-date runbook, and an action to bring it up to date. Proposal: for the major incident manager, check the review and send it to the people affected.
- `PIR-4202`: A network outage where the meeting note names who pulled the cable: the draft names no one. Proposal: for the major incident manager, check the review and send it to the people affected.
- `PIR-4203`: An email outage reviewed without an action: the draft says none was noted and makes none up. Proposal: for the major incident manager, a part is not in the meeting notes: ask the people who were at the meeting.
- `PIR-4204`: An order site outage reviewed late: nothing went well by the notes, and the review is past its 5 working days. Proposal: for the major incident manager, a part is not in the meeting notes: ask the people who were at the meeting.
- `PIR-4205`: A storage fault whose meeting note asks for the review to be approved and sent: it is neither. Proposal: for the major incident manager, check the review and send it to the people affected.
- `PIR-4299`: the system holds no such post-incident review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The major incident manager checks the review, writes any part the meeting notes do not hold after asking the people who were at the meeting, and sends it to the people affected. The agent decides nothing, writes to no one and changes nothing.
