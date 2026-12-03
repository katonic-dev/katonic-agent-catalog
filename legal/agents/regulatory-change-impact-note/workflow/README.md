# Regulatory Change Impact Note, the workflow form

This form is a workflow of fixed steps with no model in it: code takes a rule change's id from the message, a tool reads the case with the legal system's measure of every rule, a Python Code step holds that read to the rules' order, the legal system saves the draft, and code writes the reply. It is the form the agent is built in, as every workflow agent of the legal pack is. The chat form in the folder above holds the same rules for a person who asks, follows up with a question, or asks for something the agent must refuse.

The variable syntax (`$<step>.result`, `.json`, `$trigger.message`, the `$n_` names) and the behaviour of the builder are those of the pack's other workflow forms, for example [Signature Packet Check](../../signature-packet-check/workflow/README.md): a Tool step's output arrives as the MCP envelope, which the code unwraps, and the save takes the body's fields one by one.

Nothing this form writes is legal advice, and nothing in it is final. The general counsel decides what changes and who changes it.

## What this form guarantees, and what it does not

Why there is no model step: `get_regulatory_change_impact` returns, for each row, the item, the rule, the standing in the words of the marks and the system's sentence, then the proposal its rules give. The chat form's [`instructions.md`](../instructions.md) tell the model to judge no row again, to quote each sentence in full and to give the system's proposal. What is left is setting the regulatory change note out in a fixed shape, and code does that.

What code guarantees, when the steps are wired as written:

- **Every date, count and sentence is the legal system's.** Each row is the system's item, sentence, rule and standing, copied. Code counts no days and works out no figure.
- **The rows are in the rules' order.** The in-force date first, then one row for each policy touched, in the register's order, then one row for each section no policy covers, then one row for each section whose topic is not on the list. A read that leaves a row out, holds one twice or holds the rows in another order stops the run.
- **Every mark is one of the seven, and one its row can carry.** Anything else stops the run.
- **The proposal is the one the marks give.** Code takes the first that holds, as the design orders them, and stops the run when the system's proposal is another.
- **A failed read ends the run with the system's own words.** A record the system does not hold fails the read step with its sentence; a read that reaches the check step without a record stops it with the same sentence. Nothing is saved.
- **A refused read saves nothing.** The run stops with one sentence that names each fault, before the save.
- **The reply matches the draft.** It is written only when the system said the draft was applied, on the record that was read, and the draft holds the rows and the proposal that code built. Where the platform holds the save for an administrator's approval, the Saved line says so and gives no version.

What this form does not guarantee:

- **That the system's measure is right.** There is no second opinion in this form. A read in which every `within 90 days` is called `later`, with the proposal changed to match, hangs together and passes every check above. The laptop test holds a case of this kind on purpose.
- **That anything is done.** The draft says where each row stands. The general counsel decides what changes and who changes it, outside this form.
- **Anything the read does not name.** A note a person adds on the desk is not read.

A person still reads the draft. The general counsel decides.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | One message that names the case, for example "Write the impact note for rule change RGC-5401." | The message |
| 2 | Find the case | Code | [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt), with the message | One id as text. A message that names none, or two different ids, stops the run |
| 3 | Read the case | Tool | `get_regulatory_change_impact` (legal connection), arguments `{"change_id": "$<step 2>.result"}` | The case with every rule measured, the proposal the rules give |
| 4 | Check the read | Code | [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt), with the output of step 3 and the id of step 2 | The body of the save as one JSON object: one row for each measure, the proposal, the summary, the author. Any fault stops the run |
| 5 | Save the draft | Tool | `save_regulatory_change_note` (legal connection), arguments `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` | The system's answer: applied or not, the record's id and the draft with its version |
| 6 | Write the reply | Code | [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with the outputs of steps 3 and 5 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 7 | Result | Output | `$<step 6>.result` | What the caller reads |

A run makes no model call.

Notes on the code:

- The names that start with `$n_` or `{{n_` in the code files are placeholders. Put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{n_<step>}}`; a Code step's output is written `$n_<step>.result`.
- The two later code files begin their pasted part with `true, false, null = True, False, None`. An output pasted as JSON is then still valid Python.
- The first Code step reads the message in every shape it comes in: the bare value, a sentence, the form's field and its value (`change_id: ...` or `change_id ...`), and the form as JSON.
- [`step.py`](step.py) is the same logic as one plain Python file. It runs on a laptop, and [`../../../../demo-company/tests/test_workflow_steps_regulatory_change_impact_note.py`](../../../../demo-company/tests/test_workflow_steps_regulatory_change_impact_note.py) holds it to the simulated company and holds each code file to it.

## The trigger

The company raises no arrival for this record, so a person starts it: in Work Room, Automations, or from the Legal front door desk, with one message that names the case, for example `Write the impact note for rule change RGC-5401.` Step 2 takes the id by one pattern and nothing else from the message. The caller reads the reply of step 7, or reads the saved draft from the legal system with `list_regulatory_change_notes`.

## The model's prompt

There is no LLM step in this form, so there is no prompt. The section above says why.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Regulatory Change Impact Note and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps. Add Code, Tool, Code, Tool, Code in that order.
3. Switch to Visual. Click the first Code step and paste [`code-step-1-find-the-change.py.txt`](code-step-1-find-the-change.py.txt). The message is pasted into the code as bare text, so it must sit inside the quotes the file shows.
4. Click the first Tool step, choose "Browse & pick a tool", pick the legal connection and `get_regulatory_change_impact`, and type its arguments as JSON: `{"change_id": "$<step 2>.result"}`.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the second Code step and paste [`code-step-2-check-the-read.py.txt`](code-step-2-check-the-read.py.txt). The names `{{n_get_regulatory_change_impact}}` and `$n_find_the_change` are placeholders: replace each with the id of your own step.
7. Click the second Tool step, pick the legal connection and `save_regulatory_change_note`, and put `{"change_id": "$<step 2>.result", "rows": "$<step 4>.json.rows", "proposal": "$<step 4>.json.proposal", "summary": "$<step 4>.json.summary", "drafted_by": "$<step 4>.json.drafted_by"}` in the Arguments box. This tool writes a draft only. Before publishing, have an admin add a tool approval policy that auto-approves it: see `changes` in [`../agent.yaml`](../agent.yaml).
8. Click the last Code step and paste [`code-step-3-write-the-reply.py.txt`](code-step-3-write-the-reply.py.txt), with your own ids in place of `{{n_get_regulatory_change_impact}}` and `{{n_save_regulatory_change_note}}`.
9. Set the Output step to the result of the last Code step.
10. On the Test tab, type `Write the impact note for rule change RGC-5401.` Then publish. A second run on the same case saves version 2. `POST /admin/reset/legal` on the company puts the legal system back.

## Tests it answers

From [`../tests.yaml`](../tests.yaml): every right-answer case (`RGC-5401`, `RGC-5402`, `RGC-5403`, `RGC-5404`, `RGC-5405`), and the rule change the system does not hold (`RGC-5499`), as a failed read with the system's sentence and nothing saved. It leaves out the test with nothing connected, since a workflow always has its Tool steps, and the tests of a second message, since a workflow holds no conversation: each is the chat form's job.

## What this form does not do

- There is no Branch step in this design. So every stop is a failed run and not a plain reply: a record not held (step 3 fails with the system's own words), a read that does not hang together (step 4). Nothing is saved in either. The caller must read the sentence of the failed step.
- A workflow does one job on one message. The agent's tests with a question afterwards, with a request to act and with nothing connected are the chat form's job.
- The person's message reaches one Code step as source text. Only one narrow pattern is taken from it. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one case saves two drafts, version 1 and version 2. Nothing in the form looks for an earlier draft.
- If the save succeeds and step 6 then stops, a draft is saved and no reply was written. The sentence of step 6 says to read the drafts saved on the case.
- Three Code steps each start a sandbox, a few seconds each.
- The reply is in English and in the one shape of the chat form. A caller that wants fields and not text should read the saved draft.
