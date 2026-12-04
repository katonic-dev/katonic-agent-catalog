# Service Desk Reply Draft

Drafts the reply to a question a member of staff raised on the service portal, against the reply rules IT-RD-1 to IT-RD-4, one row for each rule, so that the service desk analyst checks it and sends it: the IT help page a model picks from the closed list, with the words of the ticket the pick rests on, the reply in that page's own words, whether the service desk holds the page as disagreeing with another, and whether the question names one person's own record, each with the sentence of the company's service desk system. It sends nothing and closes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when a member of staff raises a question on the service portal |
| How people meet it | Work Room, Automations, with the form; the service desk analyst reads the result |
| Reads from | The company's service desk system: a question's reply question (its own words and the closed list of IT help pages), then the question with the model's pick measured, the page's words and the reply rules, in two reads |
| Changes | Saves a draft reply draft. The ticket is unchanged; no reply is sent, nothing is closed, and no one is written to. |

## What it does

- Reads the question's reply question, every time: the ticket's title and description in the words of the person who raised it, and the closed list of IT help pages, each with its title. The question names no person.
- Has a model pick the one page that answers the question, or none, with the words of the ticket the pick rests on. The model writes nothing else.
- Reads the question with the pick measured, and writes one row for each rule, IT-RD-1 to IT-RD-4, with the system's sentence and its standing as the mark.
- Gives the reply in the proposed page's own words, whole.
- Marks a page the service desk holds as disagreeing with another as for the IT compliance lead, with both pages' figures.
- Marks a question that names one person's own ticket, request, account or device as look it up, and says nothing of where it stands.
- Saves the reply draft as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a reply, close the ticket or write to the person who raised it.
- Write a reply in its own words, or add to a page's words.
- Choose between two pages that disagree.
- Say where one person's ticket, request, account or device stands.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reply. For the service desk analyst. Not sent.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Service Desk Reply Draft".
- **The form.** One field, "Question": the question's id.
- **What else starts it.** A webhook. When a member of staff raises a question on the service portal, the arrival `question-raised` calls the workflow's webhook with the question's id. On the simulated company, `POST /admin/simulate/question-raised` makes one arrive, numbered from `SDT-5951`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SDT-4801`: A question on the authenticator app on a new phone: HOW-1, in its own words. Proposal: for the service desk analyst, check the reply and send it.
- `SDT-4802`: A tablet left on the train: HOW-7, call extension 4100 at once. Proposal: for the service desk analyst, check the reply and send it.
- `SDT-4803`: The length of a new password: HOW-3 answers it, and the service desk holds HOW-3 as disagreeing with ITP-3, so the IT compliance lead settles it first. Proposal: for the IT compliance lead, settle which page applies before the reply is sent.
- `SDT-4804`: Access to the quality folder, with the person's own request ARQ-6003 named: HOW-5, and the analyst looks up ARQ-6003. Proposal: for the service desk analyst, look up the record the question names before the reply is sent.
- `SDT-4805`: The canteen menu app: no page answers it, and the analyst replies by hand. Proposal: for the service desk analyst, no page answers the question: reply by hand.
- `SDT-4806`: Working from home for a week: HOW-4, the remote access client. Proposal: for the service desk analyst, check the reply and send it.
- `SDT-4899`: the system holds no such question. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The service desk analyst checks the reply and sends it, or replies by hand where no page is proposed. The IT compliance lead settles which page applies where two disagree, and the analyst looks up any record the question names. The agent decides nothing, writes to no one and changes nothing.
