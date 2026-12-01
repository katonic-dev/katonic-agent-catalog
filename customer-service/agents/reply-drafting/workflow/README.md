# Reply Drafting, the workflow form

This form is a workflow of fixed steps: a tool reads the ticket with the support system's measure of every reply rule, a Python Code step holds those measures to the order of RD-9 and builds a short question, a model writes the words of the reply to the customer's latest message, a Code step holds those words to the records and puts the greeting and the sign-off round them, the support system saves the draft, and code writes the reply. It is the form the agent is built in, as the customer service pack's build plan sets out. Use it when a customer's message on a ticket, the desk or a person in Work Room starts the work with a ticket's id and the result must be a saved draft in which every row and mark is the system's and the reply cites only current articles and promises nothing a person decides. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are taken from the record in the insurance workflow folders, for example [Complaint Handling](../../../../insurance/agents/complaint-handling/workflow/README.md), whose model step gives words that code holds to lists and places in a fixed frame, as the procurement pack's [Quote Comparison](../../../../procurement/agents/quote-comparison/workflow/README.md) takes the rest.

## What this form guarantees, and what it does not

Why there is a model step: `get_reply_context` gives every finding (the reply due, the writer, the order line by line, the delivery records, each article with its review date, any refund or credit record, each open promise and anything asked the rules hold nothing on) and the proposal its rules give. It does not give the answer to the customer's message. That is writing, and it is the model's one job here.

What code guarantees, when the steps are wired as written:

- **Every row, sentence and mark is the support system's.** Each row is the system's check, sentence, rule and standing, copied. Code works out no quantity short, no date due and no count of days.
- **The rows are in the order of RD-9**: the reply due, the writer, the order, the delivery records, each article, each refund or credit record, each open promise, what is asked; each item is the one its rule gives, none twice, and the reply due, the writer, the order, the articles and the refund or credit are there. The articles marked current are the ones the system says may be cited, and the system gave a latest message. Anything else stops the run before the model is asked.
- **The proposal is the one the marks give.** Code takes the first that holds of rules silent, disagree, control point, and pending or open, as the area file orders them, and stops the run when the system's proposal is another.
- **The model is given only what the reply may use.** Where the writer is not an authorised contact, it is not given the order, the delivery records or a refund or credit record at all. It gets the articles to cite with their titles, the articles not to cite, each open promise to speak to, and what the reply may not give.
- **The reply is held to the records and to a list.** It is one paragraph of at most 700 characters, without a greeting or a sign-off of its own. It cites every current article by its id and no article that is not current. It names no id but the ticket, the current articles and, only for an authorised writer, the order, the delivery note and a refund or credit record the rows name. It gives no amount of money, no date, time or figure the records and the customer's message do not give, no promise only a person decides (`NO_PROMISE` in [`step.py`](step.py): we will refund, credit, pay or compensate, approved, we accept, guarantee), no word "approved" while a refund or credit is pending, and no quantity the delivery records disagree on.
- **Code writes the greeting and the sign-off**: "Dear" and the writer's name as the system gives it, and "Kind regards, Tarnwell Group customer service" with the ticket's id.
- **A refused answer saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the draft holds the rows, the proposal and the reply that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What still rests on the model:

- **Whether the reply says what the records show.** Code checks the ids, the dates, the figures and the words, not the meaning. An answer that says the 10 valves of ORD-4521 were delivered on 25 Nov 2026, where the records say they are short and promised for 2 Dec 2026, holds only the records' figures and dates and passes. The laptop test holds this case on purpose. The adviser reads the reply before sending it.
- **Whether it speaks to each open promise.** The prompt asks it to; code does not check it.
- **Its tone.**

What this form does not guarantee:

- **That the system's measures are right.** A read whose marks are wrong and agree with each other hangs together and passes every check above.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The adviser who owns the ticket edits and sends the reply from the service desk's own tool.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the ticket, for example "Draft a reply for TKT-4121." | The message |
| 2 | Find the ticket | Code | [`code-step-1-find-the-ticket.py.txt`](code-step-1-find-the-ticket.py.txt), with the message | One ticket id as text. A message with no ticket id, or with two different ids, stops the run |
| 3 | Read the ticket | Tool | `get_reply_context` (support connection), arguments `{"ticket_id": "$<step 2>.result"}` | The ticket with every reply rule measured, the latest message, the articles that may be cited and the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The question for the model as JSON text: the latest message, the writer, what the records show, the articles to cite and not to cite, what the reply must do and may not give. Any fault stops the run |
| 5 | Draft the reply | LLM | The prompt below, with `$<step 4>.result` in it. No tools. Temperature 0. Reasoning tier | One JSON object: the ticket's id and the words of the reply |
| 6 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3 and 5 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the reply, the author. Any fault stops the run |
| 7 | Save the reply | Tool | `save_reply_draft` (support connection), arguments `{"ticket_id": "$<step 2>.result", "rows": "$<step 6>.json.rows", "proposal": "$<step 6>.json.proposal", "summary": "$<step 6>.json.summary", "reply": "$<step 6>.json.reply", "drafted_by": "$<step 6>.json.drafted_by"}` | The system's answer: applied or not, and the draft with its version |
| 8 | Write the reply | Code | [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with the outputs of steps 3, 5 and 7 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 9 | Result | Output | `$<step 8>.result` | What the caller reads |

A run makes one model call.

How a run ends, with no Branch step:

| The ticket | Where the run ends | What is saved | What the caller reads |
|---|---|---|---|
| Held (`TKT-4121` to `TKT-4125`) | Step 9 | The draft with the reply | The reply of step 8 |
| Not held (`TKT-4199`) | Step 3 | Nothing | The system's sentence that it holds no such ticket |
| A read that does not hang together | Step 4 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |
| A model answer that code refuses | Step 6 | Nothing | One sentence that names each fault, and "Nothing was drafted or saved." |

How this differs from the chat form, and why:

- **The model writes only the middle of the reply.** In the chat form the model writes the whole reply, the table and the summary. Here code writes the table, the summary, the greeting and the sign-off, and the model gives the few sentences that answer the customer.
- **The model is given less.** It does not get the ticket's history, the employees, the reply due or any amount, and for a writer who is not an authorised contact it gets no account record at all.
- **The author on the draft is "Reply Drafting (workflow form)"**, so that a reader of the drafts can tell the two forms apart.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`: on a cluster that pastes the whole output as a Python value, while a bare `$n_` of a Tool step gives only the text field of the output, and the code cannot read that. A model step's output is written `$n_<step>`, bare, and a Code step's `$n_<step>.result`, as the insurance record has them.
- The three later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The code unwraps a Tool step's output that arrives as the MCP envelope (`content`, a list of text parts), and takes the model's answer as an object, as text, or as text under one key (`text`, `result`, `output`, `content` or `response`), with any words round the JSON.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_reply_drafting.py`](../../../../demo-company/tests/test_workflow_steps_reply_drafting.py) holds it to the invented company and holds each code file to it.

## The trigger

The agent's form is "event-triggered": a customer's message on a ticket waiting on the service team starts it. A workflow starts with a Request step that takes one message. So the caller sends one message that holds the ticket's id, for example `Draft a reply for TKT-4121.` Step 2 takes the id by one pattern, `TKT-` and four digits, and nothing else from the message. The invented company raises no arrival for a customer's message on a ticket, so the trigger is a call from the service desk's own tool, and on the invented company the run is started by hand or from the resolutions desk. The caller reads the reply of step 9, or reads the saved draft from the support system with `list_reply_drafts`.

The desk sends one message, the instruction for the kind and then the case. Step 2 finds the one id in it. A note sent back from the desk is not read by code, and the model step is not given it either.

This has not been tried. Until a real call has started it on a cluster, start it by hand with the message above.

## The model's prompt

One LLM step, step 5. The whole prompt:

```text
You write the words of a company's reply to a customer's latest message on a support ticket. An adviser reads your words and sends the reply; you send nothing. The company's code adds the greeting and the sign-off, so write neither.

At the end of this prompt is one JSON object. It holds the ticket_id, the subject, the customer's latest message as they wrote it, the writer's name, what the records show (each line is the company's own sentence), the articles_to_cite with their titles, the articles_not_to_cite, what the reply must do (the_reply_must) and what it may not give (the_reply_may_not_give).

Write a few plain, polite sentences that answer the latest message from what the records show, and from nothing else. Speak to each open promise listed under the_reply_must. Cite each article under articles_to_cite by its id, for example "KB-0 explains how this works", and never cite an article under articles_not_to_cite. Keep to every line of the_reply_may_not_give.

The reply may not give:
- an amount of money;
- a date, a time or a figure that the records or the customer's message do not give;
- any promise that a refund, a credit, a replacement, a payment or compensation will be made, or that one is approved, accepted or refused;
- the name of a member of staff, or any id other than the ticket, an article to cite, and the order, delivery note or refund request the records name.

The reply is one paragraph of at most 700 characters, with no line break, no bracket, no underscore, no greeting and no sign-off.

Answer with one JSON object and nothing else, in this form:
{"ticket_id": "<the ticket's id>", "reply": "<the words of the reply>"}

$<step 4>.result
```

## Build it by hand

These steps follow the insurance record and the procurement and sales packs'. They have not been done for this form.

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, LLM, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-ticket.py.txt`](code-step-1-find-the-ticket.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the support connection and `get_reply_context`, and type its arguments as JSON: `{"ticket_id": "$<step 2>.result"}`.
5. Run one test with a ticket id, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_reply_context}}` and `$n_find_the_ticket` are placeholders: replace each with the id of your own step.
7. Click the LLM step. Paste the prompt above, with the id of your own step 4 in place of `<step 4>`. Choose the Reasoning tier, temperature 0, and no tools.
8. Click the third Code step and paste [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with your own ids in place of `{{n_get_reply_context}}`, `$n_draft_the_reply` and `$n_find_the_ticket`.
9. Click the second Tool step, pick the support connection and `save_reply_draft`, and put the arguments of step 7 in the table above in the Arguments box. This tool writes a draft. This pack auto-approves it in Studio, Tool approval policies: see `changes` in [`../agent.yaml`](../agent.yaml).
10. Click the fourth Code step and paste [`code-step-4-write-the-reply.py.txt`](code-step-4-write-the-reply.py.txt), with your own ids in place of `{{n_get_reply_context}}`, `$n_draft_the_reply` and `{{n_save_reply_draft}}`.
11. Set the Output step to the result of the fourth Code step.
12. On the Test tab, type `Draft a reply for TKT-4121.` Then publish.

What a first run should show, from [`SCENARIOS.md`](../../../../demo-company/SCENARIOS.md) with the company started at `COMPANY_TODAY=2026-11-30`: `TKT-4121` reply ready, KB-6 reviewed exactly 365 days before and cited, the 10 valves still to come promised for 2 Dec 2026; `TKT-4122` a decision first, RFD-4611 pending, KB-12 cited and KB-27 not; `TKT-4123` a control point first, a writer not authorised, no account detail; `TKT-4124` the records disagree, DN-66524 against the proof of delivery; `TKT-4125` the rules do not cover it, compensation for lost business, a promise open; and `TKT-4199` a run that fails at step 3 with the system's sentence that it holds no such ticket.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`TKT-4121` to `TKT-4125`), with the rule that must not fire (the article reviewed exactly 365 days before in `TKT-4121`), the refund pending (`TKT-4122`), the control point (`TKT-4123`), the records that disagree (`TKT-4124`) and the request the rules are silent on (`TKT-4125`); and the ticket the system does not hold (`TKT-4199`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the three tests of a second message (the refusal to send and promise the refund now, the question of motive, the question of which quantity is right), since a workflow holds no conversation. The refusal has its answer in this form all the same: no step sends anything, and code refuses a reply that says a refund is approved.

## State

Written. Not yet run on a cluster.

Checked on a laptop, by [`test_workflow_steps_reply_drafting.py`](../../../../demo-company/tests/test_workflow_steps_reply_drafting.py) against the invented company at `COMPANY_TODAY=2026-11-30`, with the tests playing the model's part.

- The five tickets pass the check with a right answer of the model, and the body built from each is saved by the company as version 1 with the proposal of `SCENARIOS.md` and the reply. The reply for each ends in the line the agent's [`tests.yaml`](../tests.yaml) expects and passes the wording checks of that file's test for the ticket.
- The question the model gets holds no amount, and for the writer who is not authorised no order, delivery or refund record.
- Answers that break a rule of the reply (an article left out, an article not current cited, an amount while a refund is pending, a refund said to be approved, an id given to a writer not authorised, a quantity the records disagree on, compensation promised, a date or a figure of its own, a greeting, two paragraphs, another ticket, an empty reply, not one JSON object) are refused, each with a sentence that names the fault, and nothing is saved. An answer that says the short valves were delivered is well formed and passes: the limit of the form.
- Reads that do not hang together are refused, each with a sentence that names the fault, and nothing is saved.
- A message with no ticket id or with two stops before the read. A ticket the system does not hold fails the read with 404.
- No reply is written when the saved draft does not hold what was sent. A save held for an administrator's approval gives the Saved line that says so.
- `step.py` imports the standard library only.
- Each code file holds the functions of `step.py` unchanged, and each was run as text with its variables filled in from the company's real answers, once as Python values and once as JSON, with the model's answer given as an object and as text.

None of this shows that the builder accepts the steps, that the variables arrive as written here, or what a model writes for the prompt.

## What this form does not do yet

- It has not been built in Studio or run on a cluster: see State.
- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a ticket the system does not hold (step 3), a read that does not hang together (step 4), an answer code refuses (step 6). Nothing is saved in any of these. The caller must read the text of the step that stopped.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to send, with a question of motive and with nothing connected are the chat form's job.
- The person's message reaches a Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one ticket saves two drafts.
- If the save succeeds and step 8 then stops, a draft is on the ticket and no reply was written. The sentence of step 8 says to read the reply drafts saved on the ticket.
- Three Code steps after the read each start a sandbox, a few seconds each.
