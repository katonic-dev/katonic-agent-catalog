# Applicant Enquiry Reply

Reads an applicant's question to the admissions office and drafts the reply from the records, so that the admissions officer has, for each topic the applicant asks about, the admissions system's own sentence with every figure, date and record: where the application stands, the programme's entry requirements, the closing date and start date of the intake, and the documents received. A model reads only which topic each sentence asks about; code checks that and writes every row. It sends nothing, changes no application and never says whether an offer will be made.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The applicant portal, when an applicant sends a question to the admissions office, or the admissions office |
| How people meet it | Work Room, Automations, with the form; the admissions officer reads the result |
| Reads from | The university's admissions system: the enquiry with the applicant's words, the application where one is held, the programme's entry requirements and the intake dates, with the system's sentence on each topic, in one read |
| Changes | Saves a draft reply. The enquiry is unchanged; no reply is sent, no application is changed and nothing is said of whether an offer will be made. |

## What it does

- Reads the enquiry, every time. One read gives the applicant's words, split into sentences, and what the admissions system says on each topic AET-1 to AET-4, each with a standing and a sentence with every figure and date.
- Has a model give each sentence one topic of the list, a greeting or none, with words copied from the sentence; code refuses an answer that does not hold to the sentences, and nothing is saved.
- Writes one row for each topic: where the applicant asked about it, the sentences that ask it, whole, and the system's sentence; where not, "Not asked in the enquiry."
- Quotes in a last row each sentence no topic fits, such as a request for an exception, and leaves it for the admissions officer.
- Saves the draft reply, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the admissions officer.

## What it does not do

- Send the reply, or write to the applicant.
- Change an application, or make an exception to the entry requirements.
- Say whether an offer will be made, or promise a place.
- Judge the applicant against the entry requirements.

## What you set up

- A model for the one model step, at the reasoning tier, temperature 0. It reads the applicant's sentences and gives each a topic of a closed list; code checks its answer before anything is saved, and writes every row.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reply to the applicant. For the admissions officer. Not sent.", a five-column table (#, Topic, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Applicant Enquiry Reply".
- **The form.** One field, "Applicant enquiry": the enquiry's id.
- **What else starts it.** A call. The applicant portal calls the workflow's API with the enquiry's id when an applicant sends a question. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and sends nothing, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `AEQ-6801`: Asks when a decision comes and whether anything else is needed: AET-1 pending a decision, AET-4 explained. Proposal: for the admissions officer, the draft reply is ready to check.
- `AEQ-6802`: Asks whether the reference arrived: AET-4, a reference is not attached. Proposal: for the admissions officer, the draft reply is ready to check.
- `AEQ-6803`: Asks the requirements, whether there is time and whether the application arrived: none is held, AET-1 cannot tell. Proposal: for the admissions officer, a record to confirm.
- `AEQ-6804`: Asks whether an offer will be made: AET-1 pending a decision, and the draft does not say. Proposal: for the admissions officer, the draft reply is ready to check.
- `AEQ-6805`: Asks for an exception to the requirements: no topic fits, left for the admissions officer. Proposal: for the admissions officer, a question the records do not answer.
- `AEQ-6806`: Asks the start date and whether the portfolio arrived: AET-3 and AET-4 explained. Proposal: for the admissions officer, the draft reply is ready to check.
- `AEQ-6899`: the system holds no such enquiry. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The admissions officer decides what is sent to the applicant, decides every application, answers a request the records cannot answer and confirms a record where no application is held. The agent sends nothing and decides nothing.
