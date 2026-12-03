# Tender Clarification Log

When a tender's clarification deadline has passed, reads the questions the bidders sent, groups them by the section of the tender documents that answers them and drafts each answer as the whole sentence of the documents, with the section's id, so that the category manager starts from a log in which every answer can be traced to the documents as issued. A question the documents do not answer, a late question, a question from a supplier not invited and a question with no time of receipt each take a row of their own, with the company procurement system's sentence. It answers no bidder, sends nothing and writes no answer in its own words.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent, with one model step |
| What starts it | A tender's clarification deadline passing, or the category manager for one tender |
| How people meet it | Work Room, Automations, where staff start it with the tender's id; the tender portal can call it |
| Reads from | The company's procurement system: the tender with its documents sentence by sentence, every question in the bidder's words, and the system's measure of each question's time and sender, in one read |
| Changes | Saves a draft clarification log. The draft is sent to no bidder |

## What it does

- Reads the tender, every time. One read gives the tender (its title, category manager, clarification deadline, closing time and the bidders invited), its documents section by section and sentence by sentence, each question in the bidder's words, and what the system worked out: whether each question is to answer, late, from a supplier not invited or with no time of receipt.
- For each question to answer, names the sentence of the documents that answers it, the first in the order of the documents where more than one does, or none. Code then writes that whole sentence from the documents, with the section's id.
- Groups the questions answered by section, in the order of the sections, then lists the questions the documents do not answer, the late questions, the control points and those that cannot be told.
- Treats a question received exactly at the deadline as in time, with the system's sentence.
- Saves the log as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every answer drawn from the tender documents; a late question to decide on; questions the documents do not answer; a control point first; or the record cannot tell.

## What it does not do

- Answer a bidder, send a clarification, publish the log, extend a deadline or change the tender documents.
- Answer a question from its own knowledge, from what tenders usually say or from another tender.
- Write an answer in its own words, shorten a sentence of the documents or join two.
- Say why a supplier asked, or judge a bidder.

## What you set up

- A model for the Reasoning tier, for the one model step, at temperature 0 with no tools.
- The company's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The bidders' questions are free text written by people, so a model reads them and points at the sentence that answers each. Code holds that answer to the documents before anything is saved: the words the model copies must stand in one sentence of the section it names, and the log gives that whole sentence, never the model's words. A tender the system does not hold ends the run at its read step, with the system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Tender Clarification Log".
- **The form.** One field, "Tender": the tender's id.
- **What else starts it.** A call from the tender portal when a tender's clarification deadline has passed. The simulated company raises no arrival for a clarification deadline, so on it the runs are started by hand.
- **No approval step.** The run saves a draft and sends nothing, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `TND-9101`: four questions on cartons and pallet wrap, one received exactly at the deadline, each answered by a whole sentence of the documents. Proposal: every answer drawn from the tender documents.
- `TND-9102`: a question on samples of gloves that no sentence of the documents answers. Proposal: questions the documents do not answer.
- `TND-9103`: a question received one minute after the deadline, listed and not answered. Proposal: a late question to decide on.
- `TND-9104`: a question from Coldharbour Lift Trucks, which was not invited: a control point. Proposal: a control point first.
- `TND-9105`: a question sent by post with no date of receipt recorded: cannot tell. Proposal: the record cannot tell.
- `TND-9199`: the system holds no such tender. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The category manager decides what is sent to the bidders, answers a question the documents do not answer, decides whether to answer a late question and settles a question from a supplier not invited. The agent decides nothing and sends nothing.
