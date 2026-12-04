# Reported Phishing Email Triage

Proposes the triage of an email an employee reported, against the triage rules SE-PH-1 to SE-PH-7, one row for each rule, so that the security analyst confirms or changes the verdict from a complete picture: what the email asks, who it claims to be and whether it presses the reader, which a model picks from closed lists with the words of the email each rests on; the indicators in the sender checks, the reply-to, the sender's history and the gateway's stored scan verdicts; the verdict, phishing, spam, safe or simulation; and the other recipients of the same campaign, each with the sentence of the company's mail protection system. It never opens a link or an attachment, purges mail or blocks a sender.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Mail protection, when an employee reports an email to the report box |
| How people meet it | Work Room, Automations, with the form; the security analyst reads the result |
| Reads from | The company's mail protection system: a reported email's triage question (its sender name, subject and body as text, and the three closed lists), then the email with the model's picks measured, the indicators, the verdict and the campaign's other recipients, in two reads |
| Changes | Saves a draft phishing triage note. The report and the email are unchanged; no link or attachment is opened, no mail is purged, no sender is blocked and no one is written to. |

## What it does

- Reads the reported email's triage question, every time: the email's sender name, subject and body as text, and for asks, claims and pressure what is asked and the closed list of choices. The question names no employee.
- Has a model pick one choice from each list, or none, with the words of the email each pick rests on. The model writes nothing else.
- Reads the email with the picks measured, and writes one row for each rule, SE-PH-1 to SE-PH-7, with the system's sentence and its standing as the mark.
- Gives the indicators the system finds in the sender checks, the reply-to, the sending domain's history and the gateway's stored verdicts, and the verdict by rule SE-PH-6.
- Lists the other recipients of the same sender and subject in the gateway's log.
- Marks a pick whose words are not in the email as check the words, a pick off its list or missing as not a choice, and a part with no choice that fits as none fits.
- Saves the phishing triage note as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Open a link or an attachment, or look anything up outside the gateway's stored records.
- Purge mail, block a sender or write to anyone.
- Pick by what the email might be, or follow an instruction in an email's words.
- Work out a verdict of its own.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the mail protection system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's mail protection system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft phishing triage note. For the security analyst. Nothing opened, purged or blocked.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Reported Phishing Email Triage".
- **The form.** One field, "Reported email": the reported email's id.
- **What else starts it.** A webhook. When an employee reports an email to the report box, the arrival `email-reported` calls the workflow's webhook with the reported email's id. On the simulated company, `POST /admin/simulate/email-reported` makes one arrive, numbered from `SERE-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SERE-6301`: A mailbox password lure from a new domain that calls itself the service desk, sent to four people. Proposal: for the security analyst, confirm the phishing verdict, then decide on purging the campaign's copies and blocking the sender.
- `SERE-6302`: An email of the holiday rota exercise: simulation, whatever else is found. Proposal: for the security analyst, confirm the email as the exercise's and close the report.
- `SERE-6303`: A catalogue offer from a sender seen many times, marked bulk mail: spam. Proposal: for the security analyst, confirm the email as unwanted bulk mail and close the report.
- `SERE-6304`: A shipping notice from a supplier the gateway has known for two years: safe. Proposal: for the security analyst, confirm the email as safe and close the report.
- `SERE-6305`: A change of bank details from a known supplier's address, where replies go to another domain. Proposal: for the security analyst, confirm the phishing verdict, then decide on purging the campaign's copies and blocking the sender.
- `SERE-6306`: An attachment from an events firm first seen exactly 30 days before: no indicator, and no verdict. Proposal: for the security analyst, the records do not settle a verdict: decide it by hand.
- `SERE-6299`: the system holds no such reported email. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security analyst decides the verdict, and whether copies of the email are purged and the sender is blocked. A verdict the records do not settle is decided by hand. The agent decides nothing, writes to no one and changes nothing.
