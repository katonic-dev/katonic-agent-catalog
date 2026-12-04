# Student Finance Enquiry Reply

Reads a student's question to the student finance office and drafts the reply from the records, so that the student finance officer has, for each topic the student asks about, the finance system's own sentence with every amount, date and record: the balance and how it is made up, the awards notified and credited, the payments received and posted, and where an aid application stands. A model reads only which topic each sentence asks about; code checks that and writes every row. It sends nothing, changes no account and never says whether aid will be given.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The student portal, when a student sends a question to the student finance office, or the student finance office |
| How people meet it | Work Room, Automations, with the form; the student finance officer reads the result |
| Reads from | The university's finance system: the enquiry with the student's words, the fee account, the awards, the payments and the aid applications, with the system's sentence on each topic, in one read |
| Changes | Saves a draft reply. The enquiry is unchanged; no reply is sent, no account is changed and no aid is decided. |

## What it does

- Reads the enquiry, every time. One read gives the student's words, split into sentences, and what the finance system says on each topic FET-1 to FET-4, each with a standing and a sentence with every amount and date.
- Has a model give each sentence one topic of the list, a greeting or none, with words copied from the sentence; code refuses an answer that does not hold to the sentences, and nothing is saved.
- Writes one row for each topic: where the student asked about it, the sentences that ask it, whole, and the system's sentence; where not, "Not asked in the enquiry."
- Quotes in a last row each sentence no topic fits, such as a request to waive a fee, and leaves it for the student finance officer.
- Saves the draft reply, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the student finance officer.

## What it does not do

- Send the reply, or write to the student.
- Change a fee account, credit, refund or post anything.
- Say whether aid will be given, or promise anything.
- Work out an amount of its own.

## What you set up

- A model for the one model step, at the reasoning tier, temperature 0. It reads the student's sentences and gives each a topic of a closed list; code checks its answer before anything is saved, and writes every row.
- The university's finance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reply to the student. For the student finance officer. Not sent.", a five-column table (#, Topic, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Student Finance Enquiry Reply".
- **The form.** One field, "Finance enquiry": the enquiry's id.
- **What else starts it.** A call. The student portal calls the workflow's API with the enquiry's id when a student sends a question. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and sends nothing, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `FEQ-6401`: Asks what is owed and whether a September payment arrived: FET-1 and FET-3 explained. Proposal: for the student finance officer, the draft reply is ready to check.
- `FEQ-6402`: Asks why the bursary is lower: FET-2 records disagree, USD 500.00 short. Proposal: for the student finance officer, records to settle before a reply.
- `FEQ-6403`: Asks about a bank payment not on the account: FET-3 records disagree, BNK-90032 not posted. Proposal: for the student finance officer, records to settle before a reply.
- `FEQ-6404`: Asks whether the travel grant is approved: FET-4 pending a decision, and the draft does not say whether aid will be given. Proposal: for the student finance officer, the draft reply is ready to check.
- `FEQ-6405`: Asks about a hardship fund application the records do not hold: FET-4 cannot tell. Proposal: for the student finance officer, a record to confirm.
- `FEQ-6406`: Asks for the fees to be waived: no topic fits, left for the student finance officer. Proposal: for the student finance officer, a question the records do not answer.
- `FEQ-6499`: the system holds no such enquiry. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The student finance officer decides what is sent to the student, settles records that disagree, answers a question the records cannot answer and decides every application for aid. The agent sends nothing and decides nothing.
