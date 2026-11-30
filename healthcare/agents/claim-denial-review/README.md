# Claim Denial Review

For a claim response that denies one or more claim lines, sets out each line as the organisation's revenue system read it against the denial rules DN-1 to DN-7, so that the billing officer decides the next step from a complete picture: the payer's reason code and words, the amount, the track, who carries the amount, and what the organisation's records show against the reason (an approval on file, another claim already paid, the agreed fee, the coverage record and the payer's eligibility reply), then the filing limit for an appeal or a corrected claim as the system works it out. A patient the register flags is named in a row of their own. It gives no chance of success, and appeals, resubmits and writes off nothing.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call when a claim response with a denied line arrives, or a person starting it by hand |
| How people meet it | A claim denial: the Revenue cycle desk. Staff can also start it from Work Room, Automations |
| Reads from | The organisation's revenue system: the claim with its lines, the latest claim response with each line's amounts and reason codes, the patient from the register with any flag, the coverage with any eligibility reply, the approvals on file, other claims for the same patient, date and code, the filing limit and the system's reading of each line, in one read |
| Changes | Saves a draft denial review. The draft appeals, resubmits and writes off nothing and leaves the claim as it was |
| State | Written. Not yet built on a cluster. Its workflow of fixed steps passes on a laptop |

## What it does

- Reads the claim, every time. One read gives the claim as sent (the patient, the payer, the date of service and each line with its procedure, amount billed and any authorisation reference) and what the system worked out: the patient with any flag, the latest claim response with each line's amounts by category and reason code, the coverage and any eligibility reply, the approvals on file with their window, other claims for the same patient, date and code with their state, the filing limit, and a standing and a sentence for each line.
- Writes one row for each line, then a row for the filing limit and a row for a flagged patient, with the system's sentence and its standing as the mark: paid, records contradict, records support, disagree, rules silent, in time, limit passed or recorded. It judges no line again and works out no amount, date or count of days.
- Gives the payer's reason code and words, the amount, the track and who carries the amount as the payer's table gives them.
- Gives the filing limit with the last date and the days left in the payer's kind of day. A limit whose last date is the day of the review is in time.
- Where the coverage record and the payer's eligibility reply differ, shows both and chooses neither.
- Where the payer sends a reason code its table does not hold, gives the code as sent, marks the line rules silent and invents no meaning.
- Names a patient with the register's safeguarding or vulnerability flag in a row of their own, marked recorded, with the register's reason. The row changes no proposal.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the claim: appeal; correct and resubmit; accept the adjustment; the records disagree; or the rules are silent.

## What it does not do

- Appeal, resubmit, correct or write off a claim, or change an amount.
- Give a chance, a likelihood or a percentage of success.
- Give clinical advice, or judge whether the clinical documents support a service.
- Work out an amount, a date or a filing limit, or read a line by its own reading.
- Judge a person, or name a cause or a risk the records do not show.
- Guarantee the same words on every run. The review is a draft for the billing officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The organisation's revenue system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The denial review read already gives the claim response, the payer's table entries, the coverage, the approvals and the other claims, so the agent reads none of them apart.
- The Revenue cycle desk, which sends the claim's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

1. Build the workflow from [`workflow/README.md`](workflow/README.md): its table gives every step, and the quick way is to paste [`workflow.canvas.yaml`](workflow.canvas.yaml) into the builder's YAML editor and pick each Tool step's tool on the connection.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_denial_review` in Studio, Tool approval policies.
3. The reply keeps the shape [`instructions.md`](instructions.md) sets, which is the shape the desk reads. Code writes it; no model writes or judges anything.
4. The tests are in [`tests.yaml`](tests.yaml). [`workflow/README.md`](workflow/README.md) says which of them a workflow answers and which it leaves out, and why.

## The workflow

The agent is built once, as a workflow of fixed steps: [`workflow/README.md`](workflow/README.md) gives the steps, the code and what they guarantee, [`workflow.yaml`](workflow.yaml) the trigger, the form and the checks on a cluster, and [`workflow.canvas.yaml`](workflow.canvas.yaml) the same steps for the builder's YAML editor. It is not a chat agent with a workflow that wraps it. The steps are written and tested on a laptop and have not been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Claim Denial Review".
- **The form.** One field, "Claim": the claim's id.
- **What a run does.** It is given the message "Review the denial on claim" with that id, the same message the tests send. A Tool step reads the case, Code steps write every row, the summary and the proposal from the system's measures, the draft is saved and code writes the reply. The workflow's result is that reply, word for word.
- **What else starts it.** A call when a claim response with a denied line arrives, with the claim's id. On the invented organisation, `POST /admin/simulate/claim-response-denial` makes that call for the demo, adding a claim from `CLM-8270` with its response from `CRS-8370`. A duplicate denial with no paid claim beside it ends with an appeal; a reference to an approval whose window ended before the date of service, and an amount above the agreed fee, end with accept the adjustment.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the organisation holds after each, and one start by the call.

## Try it

Against the invented organisation at its starting data, started with `HEALTH_TODAY=2026-11-30`:

- `CLM-8201`: line 1 denied for no authorisation, but `PA-8111` covers the date of service and the line carries the reference: records contradict. Line 2 paid. Filing limit 20 working days, last date 9 Dec 2026, with Charter Day not counted. Proposal: appeal.
- `CLM-8202`: denied for a missing reference; `PA-8112` covers the date and the reference is missing from the line. The filing limit ends on 30 Nov 2026, the day of the review, and is in time. Proposal: correct and resubmit.
- `CLM-8203`: an amount above the agreed fee, carried by the organisation under the contract, and a duplicate of `CLM-8213`, already paid: both supported. Proposal: accept the adjustment.
- `CLM-8204`: coverage not active, by the payer; the coverage record shows it open and the payer's eligibility reply gives a last day of 31 Oct 2026: disagree. The register's vulnerability flag takes a row of its own. Proposal: the records disagree.
- `CLM-8205`: a reason code, `TMH-990`, that the payer's table does not hold, sent with no words: rules silent. The filing limit passed on 27 Nov 2026. Proposal: the rules are silent.
- `CLM-8299`: the system holds no such claim. Two sentences, and nothing is saved.

Everyone and everything in the invented organisation is invented.

## Where it stops for a person

The billing officer decides the next step for the claim and acts on it, settles a disagreement between the coverage record and the payer's reply, and decides how to deal with a reason code the payer's table does not hold. The agent decides nothing, judges no one, gives no chance of success and changes nothing.
