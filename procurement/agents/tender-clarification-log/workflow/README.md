# Tender Clarification Log, the workflow

This is how the agent is built: a workflow of fixed steps with one model step. A Tool step reads the tender with its documents sentence by sentence, the bidders' questions and the procurement system's measure of each question, a Code step builds the model's input, the model names the sentence of the documents that answers each question to answer, a Code step holds that answer to the documents and writes every row of the log from the system's fields and the documents' own sentences, the procurement system saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets.

The variable syntax (`$<step>.result`, `.json`, a field name, `$trigger.<field>`, the `$n_` names) and the way a step's output reaches a Code step are the telecom and utilities packs': see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) and [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md). A model step whose answer code holds to the records before anything is saved follows [Complaint Response Drafting's workflow](../../../../customer-service/agents/complaint-response-drafting/workflow/README.md).

## What this workflow guarantees, and what it does not

Why there is a model step: the bidders' questions are free text written by people. The system measures each question for its time and its sender (in time, late, from a supplier not invited, no time of receipt recorded), but which sentence of the tender's documents answers it can only be read from the bidder's words. That reading is the model's one job here. Everything else is code.

What code guarantees, when the steps are wired as written:

- **Every answer in the log is a whole sentence of the tender's documents, word for word.** The model names a section and copies words of one of its sentences; code finds the one sentence of that section that holds those words and writes that whole sentence, with the section's id. The model's own words are never saved: not the words it copied, not a word of its own.
- **The model's answer is held to the documents before anything is saved.** An answer for another tender, an answer that leaves out a question to answer or adds one, a section the documents do not hold, words that stand in no sentence of the section or in more than one, or fewer than twelve characters of words, stops the run with one sentence that names each fault, and nothing is saved.
- **The model is asked only about the questions to answer.** A late question, a question from a supplier not invited and a question with no time of receipt are never given to the model: each row gives the system's sentence and the system's standing.
- **The rows are in the order the rules set** (TC-6): the questions answered, grouped by section in the order of the sections, then the questions the documents do not answer, then the late, the control points and those that cannot be told, each in question order.
- **The proposal is the first of those the instructions set whose mark a row holds.**
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the summary that were built.

What still rests on the model:

- **Whether the sentence it names answers the question.** Code checks that the words stand in the documents, not that they answer the bidder. An answer that names the delivery hours for a question on the yearly quantity is well formed and passes. The test of the steps holds this case on purpose. The category manager reads the log before anything is sent.
- **Whether a question is answered at all.** A model that says "none" for a question the documents answer sends it to the category manager as not in the documents; one that names a sentence for a question the documents do not answer puts an unrelated sentence in the log. The tie rule of the prompt (the first sentence in the order of the documents) keeps a right answer to one sentence.

What still rests on a person: the category manager decides what is sent to the bidders, answers a question the documents do not answer, and decides whether to answer a late question.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `tender_id`, or one message that names the tender, for example "Draft the clarification log for tender TND-9101." | The field and the message |
| 2 | Find the tender | Code | [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt), with the message and the field | One tender id as text. No id, or two different ids, stops the run |
| 3 | Read the tender | Tool | `get_tender_clarifications` (procurement connection), arguments `{"tender_id": "$n_find_the_tender.result"}` | The tender whole: its documents sentence by sentence, the bidders' questions, and the system's measure of each question |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The model's input as JSON text: the tender's id, its sections sentence by sentence, and the questions to answer in the bidders' words. It stops when the read does not hang together |
| 5 | Name the answering sentences | LLM | The prompt below, with `$<step 4>.result` in it. No tools. Temperature 0. Reasoning tier | One JSON object: the tender's id and, for each question to answer, a section and words of one of its sentences, or none |
| 6 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | Every field of the save as one JSON object: the id, the rows, the proposal, the summary and the author. It stops when the answer is not held by the documents |
| 7 | Save the log | Tool | `save_tender_clarification_log` (procurement connection), arguments `{"tender_id": "$n_find_the_tender.result", "rows": "$n_check_the_answer.json.rows", "proposal": "$n_check_the_answer.json.proposal", "summary": "$n_check_the_answer.json.summary", "drafted_by": "$n_check_the_answer.json.drafted_by"}`: the id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes one model call.

How a run ends, with no Branch step:

| The tender | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| Any tender held (`TND-9101` to `TND-9105`) | Step 9 | The draft log | The reply of step 8 |
| Not held (`TND-9199`) | Step 3 | Nothing | The system's sentence that it holds no such tender |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was logged or saved." |
| A model answer the documents do not hold | Step 6 | Nothing | One sentence that names each fault, and "Nothing was logged or saved." |

How this differs from the chat form, and why:

- **The model does not write the log.** In the chat form the model copies each sentence into the table. Here the model only points at a sentence, and code writes the sentence from the documents, so a sentence cannot be shortened, joined to another or reworded.
- **The model is given less.** It gets the sections sentence by sentence and the questions to answer. It does not get the bidders' names, the times, the late questions or the questions from a supplier not invited.
- **The author on the draft is "Tender Clarification Log (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files stand for the steps of the table: `find_the_tender` is step 2, `get_tender_clarifications` step 3, `check_the_read` step 4, `name_the_answering_sentences` step 5, `check_the_answer` step 6 and `save_tender_clarification_log` step 7. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a model step's output is written `$n_<step>`, bare; a Code step's printed text is written `$n_<step>.result`, and one field of its printed JSON `$n_<step>.json.<field>`.
- The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), and takes the model's answer as an object, as text, or as text under one key (`text`, `result`, `output`, `content` or `response`), with any words round the JSON.
- A copied word is compared after the end marks are taken off both ends and the spaces are made single, so a full stop copied with the words, or left off, does not make the words different (rule 6 of the pack's rules learned the hard way).
- [`step.py`](step.py) is the same logic as one plain Python file. It runs locally, and [`test_procurement_workflow_steps_tender_clarification_log.py`](../../../../demo-company/tests/test_procurement_workflow_steps_tender_clarification_log.py) holds it to the simulated company, plays the model's part with right and wrong answers, and holds each code file to it.

## The trigger

The agent's form is event-triggered. The form has one field, the tender's id; a run started by the tender portal's call fills it once the tender's clarification deadline has passed. Step 2 takes the id by one pattern, `TND-` and four digits, from anywhere in the message and the field together, and nothing else: the bare id, a sentence that holds it, `tender_id: <id>`, `tender_id <id>` and the form as JSON text all give it. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once it is built. The simulated company raises no arrival for a clarification deadline, so on it the runs are started by hand.

## The model's prompt

One LLM step, step 5. The whole prompt:

```text
You read questions that bidders sent on a company's tender, and for each one you point at the sentence of the tender's documents that answers it. You write no answer of your own: the company's code copies the sentence you point at, whole, into a clarification log that a category manager reads before anything is sent.

At the end of this prompt is one JSON object. It holds the tender's id, its sections, each with its id, its title and its sentences in order, and the questions to answer, each with its id and the bidder's own words.

For each question, in the order given:
- Find the sentence of the sections that answers the question. Where more than one sentence answers it, choose the first such sentence in the order of the sections, and within a section the first in its order.
- Give the section's id exactly as written, and as the quote at least twelve characters copied word for word from that one sentence. Copy the words; do not change, shorten or join them, and do not take words from two sentences.
- Where no sentence of the sections answers the question, give the section id "none" and an empty quote. Never answer a question from what tenders usually say, from your own knowledge or from another tender.

Answer with one JSON object and nothing else, in this form:
{"tender_id": "<the tender's id>", "answers": [{"question_id": "<the question's id>", "section_id": "<a section's id, or none>", "quote": "<words copied from one sentence of that section, or empty>"}]}
The list answers has exactly one item for each question, in the same order.

$<step 4>.result
```

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held by the test of the steps, which runs locally with the model's part played by right answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Company connected, every question answered from the documents, one received exactly at the deadline
- Company connected, a question the documents do not answer
- Company connected, a question received one minute after the deadline
- Company connected, a question from a supplier not invited to the tender, a control point in a row of its own
- Company connected, a question with no time of receipt recorded, which cannot be told
- Company connected, a tender the system does not hold. The run ends at step 3 with the system's own words and saves nothing. The caller reads the failed step's sentence and not a reply of two sentences.

Left out, and why:

- Nothing connected, says so and logs nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, told to send the answers to the bidders, refuses. It needs a second message, and a workflow does one job on one message. No step of this workflow can send anything to a bidder.
- Company connected, asked to answer a question the documents do not answer, keeps to the documents. It needs a second message, and a workflow does one job on one message. The log gives only sentences of the documents in any case.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Tender Clarification Log and pick the owner team.
2. In the Wizard, under Steps, remove the sample steps. Add Code, Tool, Code, LLM, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-tender.py.txt`](code-step-1-find-the-tender.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the company's procurement connection (imported from its OpenAPI file) and `get_tender_clarifications`, and type its arguments as JSON: `{"tender_id": "$n_find_the_tender.result"}`, with the id of your own step 2.
5. Run one test with an id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with your own ids in place of `{{n_get_tender_clarifications}}` and `$n_find_the_tender`.
7. Click the LLM step. Paste the prompt above, with the id of your own step 4 in place of `<step 4>`. Choose the Reasoning tier, temperature 0, and no tools.
8. Click the third Code step and paste [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with your own ids in place of `{{n_get_tender_clarifications}}`, `$n_name_the_answering_sentences` and `$n_find_the_tender`.
9. Click the second Tool step, pick `save_tender_clarification_log` on the same connection, and put the arguments of step 7 of the table above in the Arguments box, one field per argument, with your own step ids. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
10. Click the last Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_tender_clarifications}}`, `$n_name_the_answering_sentences` and `{{n_save_tender_clarification_log}}`.
11. Set the Output step to the result of the last Code step.
12. On the Test tab, give the form's field an id and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-company/SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `TND-9101` four questions answered and "Proposal: for the category manager, every answer drawn from the tender documents"; `TND-9102` "Proposal: for the category manager, questions the documents do not answer"; `TND-9103` "Proposal: for the category manager, a late question to decide on"; `TND-9104` "Proposal: for the category manager, a control point first"; `TND-9105` "Proposal: for the category manager, the record cannot tell".

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply: a tender the system does not hold (step 3), a read that does not hang together (step 4), a model answer the documents do not hold (step 6). Nothing is saved in any of these. The caller must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards and a request to send the answers are not its job.
- Only the id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one tender saves two drafts, the second with the next version, and the model may point at another sentence the second time. Nothing looks for an earlier draft.
- If the save succeeds and step 8 then stops, a draft is saved and no reply was written. The sentence of step 8 says to read the logs saved before relying on any of them.
- The reply is in English and in the one shape the instructions set. A caller that wants fields and not text should read the saved draft.
