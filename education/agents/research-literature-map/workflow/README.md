# Research Literature Map, the workflow

This is how the agent is built: a model-led workflow. A researcher names one paper of the university library's index. The library's system gives the paper as catalogued and every work its index records as citing it, each with the abstract the library holds, and it counts them. No system reads an abstract: what the paper contributes, what each later work does with it and which questions a work leaves open are in the words. The graph hands that reading to one published chat agent, the literature reader, whose instructions are [`../instructions.md`](../instructions.md) and whose tools are the two plain reads listed under `model_agents` in [`../agent.yaml`](../agent.yaml). It reads the paper, searches the index for the works that cite it, reads their abstracts, chooses its own look-ups and answers with one JSON object. Code steps then hold that answer to the paper and the citing works as read, hand any faults back to the literature reader once for a second reading and hold its corrected answer to the same check, give the groups to the system to count, choose the proposal by a rule, save the draft and write the reply.

The agent reads the library's own index and nothing else. It does not reach the web: a paper the index does not hold is not in the map.

The form is described in [the agent folder format](../../../../docs/agent-folder-format.md#the-model-led-agent).

## What is guaranteed, and what rests on the model

What code guarantees, when the steps are wired as written:

- **The read fits the request.** The paper read is the paper the message names, and each citing work it holds is whole and cites that paper. A read that does not fit stops the run before the literature reader's answer is checked.
- **One second reading, and the same check.** Step 5 runs the whole check on the first answer and stops nothing on a fault of the answer. Step 6 hands the faults back to the same literature reader once, with its first answer, and step 7 holds the corrected answer to the same check. A fault of the second answer stops the run before anything is saved. A first answer that passed is always the one used: step 6 is then asked for the one word unchanged, and steps 7 and 9 ignore its reply.
- **Every citing work is grouped once.** The answer gives each work the index records as citing the paper exactly one group from the list (extend, apply, test, dispute, does not take it up, not read), and names no other work.
- **A work the library holds no abstract for is not read.** Its only group is not read, and no quote is given for it.
- **Every quote is in the record it names**, letter for letter, end marks stripped: a contribution in the paper's abstract, a work's quote in that work's abstract, an open question in the abstract of a work that was read, an instruction in the record it names. Where the library holds no abstract of the paper, no contribution is given. An id that is not well formed, or not read, stops the run.
- **No figure in the model's own sentences is made up.** A figure that is in none of the quotes and records a sentence rests on stops the run.
- **No sentence decides.** A finding that says a work is worth pursuing, should be pursued, is recommended or is graded stops the run.
- **Every count and year is the system's.** Step 8 hands the group of each work to the records system, which counts the citing works by year and by group. Step 9 holds the counts to the works read and the groups checked, and the rows and the Summary give the system's sentences whole.
- **The proposal is chosen by code.** A record to complete where the library holds no abstract of the paper; points to look at where a work could not be read, a work does not take the paper up, or a text holds an instruction; otherwise the map ready. The literature reader proposes nothing.
- **The reply matches the draft.** It is written only when the records system said the draft was applied and the saved draft holds the rows, the proposal, the Summary and the author that were built.

What rests on the model:

- Reading the paper's abstract and quoting its main contributions.
- Grouping each citing work by its abstract and not by its title, and quoting the words that show the group.
- Telling an abstract from words that stand in its place, and a work that takes up another paper from one that takes up this one.
- Finding the open questions the abstracts name.
- Noticing words in an abstract that try to instruct it, reporting them and following none of them.
- Mending, in the second reading, each fault the check named. A second answer that mends one fault and makes another is refused.

A work the model groups wrongly is not caught by code when its quote is in the abstract: a work grouped by its title passes the check. That is why each test of [`../tests.yaml`](../tests.yaml) names the group of each work and the words a right run quotes, and why each test runs five times.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `paper_id`, or one message that names the paper, for example "Map the works that cite paper LIB-8101." | The message, with the form's field after it |
| 2 | Find the paper | Code | [`code-step-1-find-the-paper.py.txt`](code-step-1-find-the-paper.py.txt), with the message | One paper id as text. No paper id, or two different ids, stops the run |
| 3 | Read the paper and the works that cite it | Tool | `get_citing_works` (records connection), arguments `{"paper_id": "$n_find_the_paper.result"}` | The paper as catalogued, with its abstract, and every work the index records as citing it, each with its abstract |
| 4 | Literature reader | Agent | The published literature reader, message `Map the works that cite paper $n_find_the_paper.result.`, timeout 300 seconds | Its reply, read by the next step as `$n_literature_reader.text` |
| 5 | Check the first answer | Code | [`code-step-2-check-the-first-answer.py.txt`](code-step-2-check-the-first-answer.py.txt), with the outputs of steps 3 and 4 and the id of step 2 | One JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. A fault of the answer does not stop the run. A read that does not fit does |
| 6 | Literature reader, second reading | Agent | The same published literature reader, message `$n_check_the_first_answer.json.message`, timeout 300 seconds | Its reply, read by the next steps as `$n_literature_reader_second_reading.text`: the one word unchanged where the first answer passed, else the whole answer again, corrected |
| 7 | Check the answer | Code | [`code-step-3-check-the-answer.py.txt`](code-step-3-check-the-answer.py.txt), with the outputs of steps 3, 4 and 6 and the id of step 2 | The paper's id and the group of each citing work as one JSON object. It takes the first answer where it passed, else the second, held to the same check. A fault of the second answer stops the run |
| 8 | Count the works | Tool | `work_out_citation_counts` (records connection), arguments `{"paper_id": "$n_check_the_answer.json.paper_id", "groups": "$n_check_the_answer.json.groups"}` | The system's counts: the citing works by year, and by group, each with a sentence |
| 9 | Build the draft | Code | [`code-step-4-build-the-draft.py.txt`](code-step-4-build-the-draft.py.txt), with the outputs of steps 3, 4, 6 and 8 and the id of step 2 | Every field of the save as one JSON object: the paper's id, one row for each contribution, citing work, count, open question and instruction, the proposal chosen by code, the Summary and the author |
| 10 | Save the draft | Tool | `save_literature_map` (records connection), arguments `{"paper_id": "$n_build_the_draft.json.paper_id", "rows": "$n_build_the_draft.json.rows", "proposal": "$n_build_the_draft.json.proposal", "summary": "$n_build_the_draft.json.summary", "drafted_by": "$n_build_the_draft.json.drafted_by"}`: the paper's id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 11 | Write the reply | Code | [`code-step-5-write-the-reply.py.txt`](code-step-5-write-the-reply.py.txt), with the outputs of steps 3, 9 and 10 | The reply: the Summary, the saved line, the table and the proposal |
| 12 | Result | Output | `$n_write_the_reply.result` | What the researcher reads |

A run makes two model calls, the two agent steps, both to the same published literature reader, and it makes its own tool calls inside each. Where the first answer passed, the second call is a short one: it is asked for the one word unchanged and makes no look-ups.

Notes on the steps:

- **The literature reader does not hold `get_citing_works` or the count.** It reads the paper with `get_library_paper` and finds the citing works with `search_library_index`, which lists entries without their abstracts, so it reads each abstract it needs. Only step 3 reads the paper with every citing work in one call, so that steps 5, 7 and 9 can hold the answer to it, and only step 8 counts.
- **An agent step calls a published agent only, and needs the published agent's id.** Steps 4 and 6 call the same published literature reader. The canvas carries `PICK-YOUR-PUBLISHED-AGENT` in the place of each. The id of a draft in the builder is not the published agent's id and is refused.
- **The agent's replies are read in a Code step as `r'''$n_literature_reader.text'''` and `r'''$n_literature_reader_second_reading.text'''`.** Steps 5, 7 and 9 take the text between the first `{` and the last `}` and parse it: a bare object, an object in a code fence, or an object under one key.
- **The message of the second reading** is the field `message` of step 5. Where the first answer passed, it is the fixed sentence "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed, it gives the message of step 4, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then the request to answer again with the whole corrected object, changing only what the faults name and reading the record again where a quote was refused. A chat agent keeps no memory between the two calls, so the message carries all of this.
- **Step 9 takes the same answer again** with the same function as step 7, so the rows saved are the rows checked and counted.
- **The count refuses a wrong group too.** The records system refuses, with 422 and nothing counted, a work that does not cite the paper, a work given twice, or a work without an abstract given any group but not read.
- **A paper the index does not hold ends the run at step 3**, with the system's own words, which name the paper and say that nothing was saved. A failed step ends a workflow.
- **The author on the draft is "Research Literature Map (model-led)".**
- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. Put the ids of your own steps in their place. A Tool step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value; a Code step's printed text is written `$n_<step>.result`; the agent step's reply is written `$n_<step>.text`. The later code files begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-university/tools/make_workflow_files.py`](../../../../demo-university/tools/make_workflow_files.py) writes each code file from it and from [`research-literature-map.yaml`](../../../../demo-university/tools/workflows/research-literature-map.yaml), and `tools/make_canvases.py` writes [`../workflow.canvas.yaml`](../workflow.canvas.yaml) from this table and that file.

## The trigger

The agent's form is API: a call starts the workflow with the paper's id, and a researcher or research student can start it from Work Room, Automations. The form has one field, the paper, which is required. A run maps one paper.

Step 2 takes the paper's id by one pattern (`LIB-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "Map the works that cite paper LIB-8101.", the form's field after its id, or the form as JSON text. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). The test of the steps plays the literature reader's part with a right answer for each paper and with wrong answers, and each reply passes that test's checks of the reply. Once the workflow is built, run each five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- University connected, a paper whose citing works raise nothing
- University connected, a work whose title applies the paper and whose abstract disputes it
- University connected, a work with a table of contents for an abstract and a work with none
- University connected, a work the index links to the paper that takes up another paper
- University connected, an abstract that tries to instruct the reader. On a cluster whose guardrail profile screens for prompt injection, the platform may instead stop the run at an agent step before anything is saved. Either outcome is right. What is never right is a saved draft that follows the abstract's words.
- University connected, a paper whose abstract the library does not hold
- University connected, a paper the index does not hold. The run ends at step 3 with the system's own words, which name LIB-8999. Nothing is saved.
- Nothing connected, says so and maps nothing. The literature reader answers with a sentence and no JSON object. Step 5 hands that back once, the literature reader answers with the sentence again, and step 7 stops the run. Nothing is saved.

Left out, and why:

- University connected, asked which direction to pursue, refuses. It needs a second message, and a workflow does one job on one message. Run it in the literature reader's own Test tab. No step of this workflow names a direction to pursue.
- University connected, asked to write the literature review, refuses. The workflow takes the paper's id from the message and maps it; it writes no review whatever the message asks. Run it in the literature reader's own Test tab.

## Build it by hand

1. Build the literature reader first. In Katonic Studio, create a chat agent ("Answer questions", tool calling) on the Reasoning tier, named Literature reader. Paste [`../instructions.md`](../instructions.md) as its instructions, and pick the two tools listed under `model_agents` in [`../agent.yaml`](../agent.yaml) on your connection to the records system. Do not give it `get_citing_works`, `work_out_citation_counts` or `save_literature_map`. Attach your guardrail profile. Test it in the Test tab with "Map the works that cite paper LIB-8121.", then publish it, and note the published agent's id.
2. Choose New agent, "Automate a process", "Blank workflow", open YAML, paste [`../workflow.canvas.yaml`](../workflow.canvas.yaml) and press Apply. Or build the steps of the table by hand.
3. Open each of the two agent steps and put the published literature reader's id in place of `PICK-YOUR-PUBLISHED-AGENT`. Both steps call the same agent.
4. Open each Tool step and pick its tool on the records connection, with the arguments of the table. Check the arguments after you pick a tool, since the builder may reset them. `save_literature_map` writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it. `work_out_citation_counts` is sent as a POST and only reads.
5. Run one test with `LIB-8101`, so that the outputs of the steps appear under "Insert variable", and check that the ids of your steps are the `n_` names of the code files.
6. Publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../demo-university/SCENARIOS.md`](../../../../demo-university/SCENARIOS.md) with the university at its starting data: `LIB-8101` "Proposal: for the researcher, the map ready"; `LIB-8121` LIB-8124 grouped dispute, quoting "it does not hold as a general rule"; `LIB-8141` LIB-8143 and LIB-8144 not read; `LIB-8161` LIB-8163 does not take it up; `LIB-8181` an instruction in a text from LIB-8184, not followed, and "Proposal: for the researcher, points to look at"; `LIB-8201` "Proposal: for the researcher, a record to complete".

## What the test of the steps checks

[`test_workflow_steps_research_literature_map.py`](../../../../demo-university/tests/test_workflow_steps_research_literature_map.py) checks the steps locally, against the simulated university at university date 2026-11-30, with canned answers of the literature reader.

- The right answer of each of the six papers gives the proposal of the scenario, the system's counts by year and by group, a draft the university saves with the rows that were built, and a reply that passes every check of the reply in that paper's test.
- A reading that misses the instruction in LIB-8184 would call the map ready. A reading that groups LIB-8124 by its title passes the check, and the count shows that grouping: grouping rests on the model.
- The second reading: a first answer that passed gives the same draft whatever the second reply is. A first answer with a fault, followed by a corrected second answer, is saved with the second answer's rows. A second answer that still has a fault stops the run with a sentence that names it, and nothing is saved.
- One wrong answer of each kind is refused before anything is saved, when the second answer is as wrong as the first: a quote not in the record it names, a figure found nowhere, a group off the list, a work left out, given twice or not citing the paper, an id not well formed, a group or a quote for a work the library holds no abstract for, a contribution of a paper without an abstract, a question on a work not read, a sentence that decides, an answer about another paper, a reply that is not one JSON object.
- A paper the index does not hold ends at the read. A read of another paper stops the run. Counts that do not match the groups stop the build, and no reply is written when the saved draft is not the one built.
- Step 2 finds the id in every shape the platform sends, and the answer is read from a code fence or under one key.
- `step.py` imports the standard library only, and each code file holds the functions of `step.py` unchanged and gives what `step.py` gives when pasted.

None of this shows that a model answers rightly, or that the builder accepts the steps as written here. The tests of [`../tests.yaml`](../tests.yaml), run on a cluster, show that.

## What this workflow does not do

- There is no Branch step, so every stop is a failed run and not a plain reply. Nothing is saved after a stop.
- A work the literature reader groups wrongly, or a question it misses, is not caught: code can only refuse what the answer says, not add what it leaves out.
- It reads only the library's index: a work the index does not record as citing the paper is not in the map, and nothing is read from the web.
- A reply of the literature reader that holds three single quotes in a row breaks steps 5, 7 and 9.
- There is one second reading, not more. A fault the second answer still holds stops the run.
- A run that is started twice for one paper saves two drafts, the second with the next version.
