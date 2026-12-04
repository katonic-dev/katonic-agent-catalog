# Third-Party Intake Pre-Screen

Reads a request for a new third party and prepares the inherent risk questionnaire pre-filled from the request's own answers, so that the third-party risk analyst sets the tier from a complete picture: each question the request answers, in its own words, each question it leaves open, and whether the vendor master holds the same vendor or a third party already provides a service in the same category, each with the sentence of the company's third-party risk system. It sets no tier and onboards no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The third-party risk system, when a member of staff raises a request for a new third party |
| How people meet it | Work Room, Automations, with the form; the third-party risk analyst reads the result |
| Reads from | The company's third-party risk system: the intake request as raised, the vendor master and the current services, with the questionnaire the system pre-filled, in one read |
| Changes | Saves a draft intake pre-screen. The request, the vendor master and the services are unchanged; no tier is set, no third party is onboarded and no one is written to. |

## What it does

- Reads the intake request, every time. One read gives the request as raised (the requester, the vendor and its company number, the service and its category, the answers of the intake form) and what the system worked out: one standing and one sentence for each question and check RX-TI-1 to RX-TI-8.
- Writes one row for each question and check, in order, with the system's sentence and its standing as the mark: pre-filled, not answered, possible duplicate or no match.
- Gives each answer in the request's own words, and leaves a question the request does not answer open.
- Puts a spend of exactly USD 50,000 a year at or above the line, with the system's sentence that says so.
- Flags a vendor with the same company number or the same name in the vendor master, and a current service in the same category.
- Keeps a vendor that only shares a word of its name with a held one as no match, and says so.
- Saves the intake pre-screen as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Set a tier, rate a third party, or say how risky it is.
- Approve or onboard a third party, or write to the requester.
- Answer a question the request leaves open.
- Say that a possible duplicate is the same company or service.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the third-party risk system's fields and sentences.
- The company's third-party risk system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft intake pre-screen. For the third-party risk analyst. No tier set.", a five-column table (#, Question, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Third-Party Intake Pre-Screen".
- **The form.** One field, "Intake request": the intake request's id.
- **What else starts it.** A webhook. When a member of staff raises a request for a new third party, the arrival `intake-request` calls the workflow's webhook with the intake request's id. On the simulated company, `POST /admin/simulate/intake-request` makes one arrive, numbered from `RXN-2901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXN-2101`: Livery printing for the delivery vans, with every answer given and no vendor or service like it: pre-filled throughout. Proposal: for the third-party risk analyst, every question is pre-filled: check the answers and set the tier.
- `RXN-2102`: Night trunking from Brindlecombe Freight, whose company number is that of a haulier already used: a possible duplicate. Proposal: for the third-party risk analyst, check the possible duplicate before the questionnaire goes on.
- `RXN-2103`: A second hosting supplier for the warehouse system while one already hosts the finance system: a possible duplicate service. Proposal: for the third-party risk analyst, check the possible duplicate before the questionnaire goes on.
- `RXN-2104`: Online safety training at exactly USD 50,000 a year, with personal data and subcontractors not answered: two questions for the requester. Proposal: for the third-party risk analyst, ask the requester the questions not answered.
- `RXN-2105`: Corvane Precision Tools for regrinding the press tools, whose name shares a word with the coil supplier: no match. Proposal: for the third-party risk analyst, every question is pre-filled: check the answers and set the tier.
- `RXN-2199`: the system holds no such intake request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The third-party risk analyst checks the pre-filled answers, asks the requester what the request leaves open, decides whether a possible duplicate is the same vendor or service, and sets the tier. The agent decides nothing, writes to no one and changes nothing.
