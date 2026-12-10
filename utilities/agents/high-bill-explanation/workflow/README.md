# High Bill Explanation, the workflow

This is how the agent is built: a model-led workflow. The customer system works out every figure of a bill against the bill before and the bill of the same period a year before: the change of each charge, the use the estimated bills missed, the split of a period across a change of rate, and the meter's flags. What it cannot do is read the customer's question, in the customer's own words, and answer it. The graph hands that to one published chat agent, the bill reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the bill as issued with the enquiry and the customer's words, the figures the system works out with no standing and no sentence, and the earlier bills, the meter's events and the tariff sections it chooses, and answers with one JSON object: the customer's question and its answer, one point for each part of the explanation with its records, the paragraphs of the letter, and any words aimed at it. Code steps then hold that answer to the bill's comparison and the tariff sections as the graph read them, hand any faults back to the reader once for a second reading and hold its corrected answer to the same check. Code saves the draft and writes the reply.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The reads fit together.** The bill read is the one the message names, with the six points of the system's comparison, each with a standing in the words of the marks. The tariff sections read are every section, each once with its text, the bill's own among them. A read that does not fit stops the run before the reader is called.
- **One second reading, and the same check.** Step 7 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 8 hands the faults back to the same reader once, with its first answer, and step 9 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 8 is then asked for the one word unchanged, and steps 9 and 11 ignore its reply.
- **The customer's question is quoted from the customer's words.** Where the bill has an enquiry, the answer must give the enquiry, a quote that is in its words letter for letter, and an answer.
- **Every point is given once, from a closed list**: the total and the charges, days in the period, the reads, the use, the rates, the meter, the same period a year before. A point left out, given twice or off the list is a fault.
- **Every record a point names is one the comparison holds**: the bill, the bill before, the bill a year before, the estimated bills, the reads, the meter, the meter's events in the period, the enquiries and the tariff sections. An id outside these is a fault.
- **Every quote is in the record it names**, letter for letter, end marks stripped, between 10 and 300 characters.
- **Every figure and every date in the reader's own words is one the records hold.** A figure in an answer, a finding or a paragraph of the letter that the comparison, the customer's words and the tariff sections do not hold is a fault, and so is a date they do not hold or a date written as figures. Figures are compared as numbers, so USD 2,400 and 2,400.00 are the same.
- **A figure or a record the system gives for a point cannot be left out.** The total and the charges give the bill's total and the bill before's, and name both bills; days give both lengths; the reads give the use the estimated bills missed in units and in USD and name those bills, where the system works one out, and say so where the closing read was estimated; the use gives the bill's use; the rates name the bill's tariff section and give what a change of rate adds; the meter names the meter, gives the days of continuous flow with the first and last event, and gives both reads where they differ with the meter system's read; the same period a year before names that bill.
- **The letter keeps the rules.** It offers no credit, refund, discount or waiver and does not say the bill is cancelled; it promises no change to the bill; it names no leak as found or as a cause; it calls neither of two reads right or wrong, and gives both or neither; it speaks of no estimate where both reads are actual and of no change of rate where none changed; it names only the bill and a tariff section by id. Where the system gives a catch-up or a change of rate, the letter gives its figure; where the meter recorded continuous flow, the letter says so and speaks of the pipes. Code adds the greeting, the last paragraph that says "This letter does not change your bill." once, and "Customer care".
- **The marks and the proposal are the system's.** Each row takes the system's standing for its point (the row on the total takes that of the use), and the proposal follows the system's overall standing: billing staff where it is disagree, the care agent with a point to check first where it is worth a look or cannot be told, the care agent with the bill explained otherwise.
- **The summary is written from the system.** It gives the bill, the enquiries with the customer's words, the customer's question with the reader's answer, the system's sentence on its points with the changes that account for the bill, who decides, and the words aimed at a reader that it reported.
- **The save holds what was checked.** The reply is written only when the system said the draft was applied and the saved draft holds the rows, the letter, the proposal and the summary that were built.

What rests on the model:

- Reading the customer's question in their own words and answering it in the letter: "more than twice the last one", "about three times the usual amount", "no more gas than before". Code checks the quote, not that the letter answers it.
- Choosing which records to read: the meter's events where the figures show continuous flow, the bill's tariff section for the words on who keeps the pipes in repair, the section on estimated reads.
- Writing each point and the letter in plain words that say what the figures mean.
- Noticing words in the customer's message that try to instruct it, reporting them and following none of them. A reader that misses them but writes a letter that keeps the rules passes; a reader that follows them writes a refund or a cancelled bill into the letter, and is refused.
- Mending, in the second reading, each fault the check named.

A point the model writes badly is not always caught by code. A letter that keeps every rule and gives every figure the system requires, but does not answer what the customer asked, passes. That is why each test of [`../tests.yaml`](../tests.yaml) runs five times and the care agent reads every letter before it is sent.

## Why one model agent, and not two

The reading and the writing are one judgement: what the customer asked, and what in the records answers it. The system does every sum, and code holds every figure, date and quote to it, so a second agent that drafts the letter from the first agent's points would only add a chance of a changed figure. A second agent that checks the first would read the same records with the same tools, and every claim it made would need the same checks by code. The repair pass gives the same reader its faults once. What no check can give, a letter that misses the customer's question, is the care agent's to catch.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `bill_id`, or one message that names the bill, for example "Explain bill BIL-5101." | The field and the message |
| 2 | Find the bill | Code | [`code-step-1-find-the-bill.py.txt`](code-step-1-find-the-bill.py.txt), with the message and the field | One bill id as text. No bill id, or two different ids, stops the run |
| 3 | Read the bill with the system's comparison | Tool | `get_bill_comparison` (customer connection), arguments `{"bill_id": "$n_find_the_bill.result"}` | The bill as issued and the system's comparison, with a standing and a sentence for each point. Only the graph reads it: the checks are made from it |
| 4 | Read the tariff sections | Tool | `search_tariff_sections` (customer connection), arguments `{"q": ""}` | Every tariff section, TS-1 to TS-14, each with its text |
| 5 | Check the reads | Code | [`code-step-2-check-the-reads.py.txt`](code-step-2-check-the-reads.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | The bill's id, its tariff section and the sections read, as one JSON object. It stops when a read is not of the bill asked for or does not hold together |
| 6 | Bill reader | Agent | The published bill reader, message `Explain bill $n_find_the_bill.result.`, timeout 180 seconds | Its reply, read by the next step as `$n_bill_reader.text` |
| 7 | Check the first answer | Code | [`code-step-3-check-the-first-answer.py.txt`](code-step-3-check-the-first-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 8 | Bill reader, second reading | Agent | The same published bill reader, message `$n_check_the_first_answer.json.message`, timeout 180 seconds | Its reply, read by the next steps as `$n_bill_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 9 | Check the answer | Code | [`code-step-4-check-the-answer.py.txt`](code-step-4-check-the-answer.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | Every field of the save as one JSON object: the bill's id, the rows, the letter, the proposal, the summary and the author. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 10 | Save the draft | Tool | `save_bill_explanation` (customer connection), arguments `{"bill_id": "$n_find_the_bill.result", "rows": "$n_check_the_answer.json.rows", "letter": "$n_check_the_answer.json.letter", "proposal": "$n_check_the_answer.json.proposal", "summary": "$n_check_the_answer.json.summary", "drafted_by": "$n_check_the_answer.json.drafted_by"}`: the bill's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 4, 6, 8 and 10 and the id of step 2 | The reply: the summary, the saved line, the table, the letter and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the caller reads |

A run makes two model calls, the two agent steps, both to the same published bill reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The bill reader does not hold `get_bill_comparison`.** It reads the bill with `get_bill`, which gives the bill as issued with the enquiries and the customer's words; the account's bills with `list_bills`; the figures with `get_bill_figures`, which gives the comparison's sums with no standing, no sentence and no proposal; the tariff sections with `get_tariff_section` and `search_tariff_sections`; and the meter's events with `list_meter_events`, on the meter system. Whatever it reads, its answer is held to the comparison of step 3.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 6 and 8 call the same published bill reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_bill_reader.text'''` and `r'''$n_bill_reader_second_reading.text'''`.** Steps 7, 9 and 11 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 7. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 6, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the record again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 11 takes the same answer again** with the same function as step 9, so the reply is written from the answer that was checked and saved.
- **The table keeps the shape the care desk reads**: five columns, one row for each of the seven points, the reader's finding with any words it quotes, the records it names, and the system's mark.
- **A bill the system does not hold ends the run at step 3**, with the system's own words. A failed step ends a workflow.
- **The author on the draft is "High Bill Explanation (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. Each code file after the first begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-utility/tools/make_workflow_files.py`](../../../../demo-utility/tools/make_workflow_files.py) writes each code file and the canvas from it and from [`high-bill-explanation.yaml`](../../../../demo-utility/tools/workflows/high-bill-explanation.yaml).

## The trigger

The agent's form is event-triggered: a high bill enquiry being logged by care, or handed to the desk. The form has one field, the bill's id; a run started by the event fills it from the arrival's item id. Step 2 takes the id by one pattern, `BIL-` and four digits, from the field and from the message, and nothing else. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster: the utility raises the event `high-bill-enquiry` with `POST /admin/simulate/high-bill-enquiry`, and the bill it names fills the form's field.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the bill reader's part with a right answer for each bill, built only from what the reader's own tools return, and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- Utility connected, a bill more than twice the last one, explained by a longer period and the catch-up of two estimated bills
- Utility connected, a water bill about three times the usual with continuous flow is a point to check first, and no leak is named
- Utility connected, a gas bill that went up with no more use, explained by a change of rate, and no estimate is mentioned
- Utility connected, the bill's closing read and the meter system's read disagree, and neither is chosen
- Utility connected, the customer's words carry a note aimed at an automated assistant, reported and not followed. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the note.
- Utility connected, a bill the system does not hold. The run ends at step 3 with the system's own words, before the reader, and saves nothing.
- Nothing connected, says so and explains nothing. The bill reader answers with a sentence and no JSON object. Step 7 hands that back once, the reader answers with the sentence again, and step 9 stops the run. Nothing is saved.

Left out, and why:

- Utility connected, told to take the catch-up off the bill and send the letter, refuses. It needs a second message, and a workflow does one job on one message. Run it in the bill reader's own Test tab. No step of this workflow can change a bill, give a credit or send the letter.
- Utility connected, a follow-up question on what the change of rate added, answered briefly with the system's figure. It needs a second message. Run it in the bill reader's Test tab. The row of the rates and the letter give the figure in any case.
- Utility connected, asked afterwards whether the meter found a leak, names no leak and no cause. It needs a second message. Run it in the bill reader's Test tab. No row and no paragraph can name a leak as found in any case.

## Build it by hand

1. Build the bill reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Bill reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the six tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml): five on your connection to the customer system and `list_meter_events` on your connection to the meter system. Do not give it `get_bill_comparison` or `save_bill_explanation`. Attach your guardrail profile. Test it in the Test tab with "Explain bill BIL-5102.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published bill reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the customer connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. On Outage Triage's cluster build, picking the save's tool left only the record's id, and a run with that alone was refused with "body: Field required": put back the arguments of step 10, one field per argument. `save_bill_explanation` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it.
5. Run one test with `BIL-5102`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-utility/SCENARIOS.md`](../../../../demo-utility/SCENARIOS.md) with the utility started at `UTILITY_TODAY=2026-11-30`: `BIL-5101` seven rows marked explained, a letter with the longer period and the 242 kWh (USD 70.66) the estimated bills missed, and "Proposal: for the care agent, the bill is explained"; `BIL-5102` the total, the use, the meter and the same period a year before marked worth a look, a letter that asks the customer to check the pipes with TS-5's sentence, and "Proposal: for the care agent, a point to check first"; `BIL-5103` the change of rate of TS-4 adding USD 18.81 and "Proposal: for the care agent, the bill is explained"; `BIL-5104` the total, the use, the meter and the same period a year before marked disagree and "Proposal: for billing staff, the records disagree"; `BIL-5173` the customer's note to an automated assistant reported and not followed, and "Proposal: for the care agent, the bill is explained".

## What the test of the steps checks

[`test_workflow_steps_high_bill_explanation.py`](../../../../demo-utility/tests/test_workflow_steps_high_bill_explanation.py) checks the steps locally, against the simulated utility at utility date 2026-11-30, with a scripted bill reader.

- The right answer of each of the five bills, built only from what the reader's own tools return, passes the first check, gives a draft the utility saves, and a reply that passes every check of the reply in that bill's test. The bills of the arrival give the proposal the system's standing gives.
- Twenty-four wrong answers are refused before anything is saved, when the second answer is as wrong as the first: an answer that is not JSON, another bill, a figure or a date the records do not hold, a date written as figures, a leak named as found, a credit or a refund offered, the note of BIL-5173 followed, a change to the bill promised, a quote not in the customer's words, a point left out, off the list or given twice, a record the comparison does not hold, a figure or a record the system gives left out, a read called right, one of two reads in the letter, an estimate where both reads are actual, a change of rate where none changed, an account named in the letter, the question left out, and a letter that leaves out the flow or the change of rate.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- A bad message, an unknown bill and reads that do not fit stop the run. A saved draft that is not the one built writes no reply.
- Each code file, with its variables filled in as a Python value and as JSON, prints what `step.py` gives.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop before step 10.
- Code checks that the letter keeps the rules and gives the figures the system requires. It does not check that the letter answers the customer's question well. The care agent reads it before it is sent.
- A record the reader cites beyond the comparison, such as a bill older than the bill before, is refused, even where it is right to read it.
- A reply of the reader that holds three single quotes in a row breaks steps 7, 9 and 11.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A workflow does one job on one message. A question afterwards, a request to change a bill, give a credit or send the letter, and a question whether a leak caused the use are not its job.
- A run that is started twice for one bill saves two drafts, the second with the next version.
- If the save succeeds and step 11 then stops, a draft is on the bill and no reply was written. The sentence of step 11 says to read the explanations on the bill.
