# Customer Security Questionnaire Draft

Drafts the answers to a customer's security questionnaire, one row for each area, so that the security assurance lead approves them from a complete picture: for each question in the customer's words, the approved answer a model picks as answering it, given word for word with its policy section or certificate; an answer whose source is out of date marked as such; and a question no approved answer answers marked as having no approved source, each in the sentence of the company's security assurance system. It never sends.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security assurance, when a customer's security questionnaire arrives |
| How people meet it | Work Room, Automations, with the form; the security assurance lead reads the result |
| Reads from | The company's security assurance system: a questionnaire's question (the customer's four questions and each area's approved answers), then the questionnaire with the model's picks measured, each source checked and each answer drafted, in two reads |
| Changes | Saves a draft questionnaire answer set. The questionnaire is unchanged; no answer is approved and nothing is sent to the customer. |

## What it does

- Reads the questionnaire's question, every time: the customer's question in each of the four areas, and each area's approved answers as a closed list.
- Has a model pick the approved answer that answers each question, or none, with the words of the question it answers. The model writes nothing else.
- Reads the questionnaire with the picks measured, and writes one row for each area, SE-QQ-1 to SE-QQ-4, with the system's sentence and its standing as the mark: not a choice, check the words, no approved source, source out of date or answer drafted.
- Gives each drafted answer word for word, with its policy section, version and review date, or its certificate and the day it is valid to.
- Marks an answer whose policy was reviewed more than 365 days before, or whose certificate has lapsed, as source out of date, with exactly 365 days still current.
- Saves the questionnaire answer set as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write an answer of its own, or change a word of an approved one.
- Approve an answer, or send anything to the customer.
- Use a source that is not current.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security assurance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security assurance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft questionnaire answers. For the security assurance lead. Not sent.", a five-column table (#, Area, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Customer Security Questionnaire Draft".
- **The form.** One field, "Questionnaire": the questionnaire's id.
- **What else starts it.** A webhook. When a customer's security questionnaire arrives, the arrival `questionnaire-received` calls the workflow's webhook with the questionnaire's id. On the simulated company, `POST /admin/simulate/questionnaire-received` makes one arrive, numbered from `SEQN-901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEQN-401`: A freight customer's four questions, each answered from an approved answer, one policy reviewed exactly 365 days before. Proposal: for the security assurance lead, approve the drafted answers for return to the customer.
- `SEQN-402`: A medical supplier asks about the hosting assurance report, which lapsed 10 days before. Proposal: for the security assurance lead, renew the out-of-date source or answer that question by hand before the questionnaire is returned.
- `SEQN-403`: A utility asks whether incident records are kept for seven years, which no approved answer covers. Proposal: for the security assurance lead, write and approve an answer for each question with no approved source before the questionnaire is returned.
- `SEQN-399`: the system holds no such questionnaire. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security assurance lead approves the answers, writes any answer the approved ones do not cover, renews any out-of-date source, and returns the questionnaire. The agent decides nothing, writes to no one and changes nothing.
