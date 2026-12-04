"""The model-step form of a pack's agent, for make_agent.py: a spec with kind: model.

The workflow is the fixed-step one with a model step in the middle. A Tool step reads the record's question (its own
words and the closed lists to pick from), a Code step checks it and writes it out, a model step picks one choice from each
list with the words of the record it rests on, a Code step reads the answer, and a second Tool step reads the record with
that answer measured by the system. From there the steps are the fixed-step ones: code builds the draft from the system's
measures, the system saves it, and code writes the reply. The model writes no row, no mark and no proposal.

The laptop plays the model: each case of the spec carries the picks a right answer gives, and each guard a wrong one.
"""
import json
import re
import textwrap
from pathlib import Path

MODEL_REQUIRED = ["question_op", "question_path", "picked", "llm_title", "tier", "prompt", "model_why", "model_rests",
                  "guards", "stop_guards", "question_reading"]


def instructions_md(m, s):
    """The fixed-step instructions, with the question read first and the measured read second."""
    text = m.instructions_md(s)
    old = f"- Read the {s['noun']} with every {s['unit']} measured before you write, every time. It comes whole in one read:"
    new = (f"- {' '.join(s['question_reading'].split())}\n- Then read the {s['noun']} with your picks measured, giving "
           f"them as the answer, before you write, every time. The table is written from that read, not from your picks. "
           f"It comes whole in that read:")
    assert text.count(old) == 1
    return text.replace(old, new)

# ---------------------------------------------------------------- step.py: the functions a model step adds

MODEL_DOC = '''checked_question(question, asked)  holds the read of the question to the @@noun@@ asked for and to its closed lists
question_text(question)         the question as the model step is given it: JSON text, and nothing else
answer_of(reply)                the model's answer as JSON text for the second read, or a stop
'''

MODEL_FUNCTIONS = '''def checked_question(question, asked=""):
    """The read of the question, held to the @@noun@@ asked for and to the closed lists the model picks from, one for
    each part the workflow asks for, in order, each with what is asked and its choices."""
    question = _loaded(question)
    if not isinstance(question, dict) or not question.get("id") or not isinstance(question.get("added_by_the_company"), dict):
        raise SystemExit("The read did not come back as one @@noun@@ with its question. %s" % NOTHING)
    if asked and question["id"] != asked:
        raise SystemExit("The message names %s and the @@noun@@ that was read is %s. %s" % (asked, question["id"], NOTHING))
    asks = question["added_by_the_company"].get("question")
    items = asks.get("items") if isinstance(asks, dict) else None
    if not isinstance(items, list) or not items:
        raise SystemExit("The read of %s gives no question with parts to pick from. %s" % (question["id"], NOTHING))
    for item in items:
        choices = item.get("choices") if isinstance(item, dict) else None
        if not isinstance(choices, list) or not choices or not item.get("item") or not item.get("ask") or \\
                not all(isinstance(c, dict) and c.get("choice") and c.get("means") for c in choices):
            raise SystemExit("The read of %s gives a part without what is asked or without its choices. %s"
                             % (question["id"], NOTHING))
    names = [item["item"] for item in items]
    if names != list(PICKED):
        raise SystemExit("The question of %s asks for %s, and the workflow asks for %s, each once, in order. %s"
                         % (question["id"], _and(names), _and(PICKED), NOTHING))
    return question


def question_text(question):
    """The question as the model step is given it: the JSON text of the question the system wrote, and nothing else."""
    return json.dumps(_loaded(question)["added_by_the_company"]["question"], ensure_ascii=False)


def answer_of(reply):
    """The model's answer as JSON text for the second read: one pick for each part, each with its choice and the words
    it rests on, as the model gave them. The reply may come as JSON text, in a code fence, or as a value with the text
    under "text". A reply that is not one JSON object with a list of picks, a part picked twice, or a part the question
    does not ask for stops the run. Whether each pick is on its list and its words are in the record is the system's
    to measure, in the second read."""
    if isinstance(reply, dict) and isinstance(reply.get("text"), str) and "picks" not in reply:
        reply = reply["text"]
    if isinstance(reply, str):
        text = reply.strip()
        fenced = re.fullmatch(r"```(?:json)?\\s*(.*?)\\s*```", text, re.S)
        try:
            reply = json.loads(fenced.group(1) if fenced else text)
        except ValueError:
            raise SystemExit("The model's answer is not one JSON object. %s" % NOTHING)
    picks = reply.get("picks") if isinstance(reply, dict) else None
    if not isinstance(picks, list) or not all(isinstance(p, dict) for p in picks):
        raise SystemExit("The model's answer holds no list of picks. %s" % NOTHING)
    out = [{"item": _plain(p.get("item")).lower(), "choice": _plain(p.get("choice")), "quote": _plain(p.get("quote"))}
           for p in picks]
    items = [p["item"] for p in out]
    twice = sorted(set(i for i in items if items.count(i) > 1))
    if twice:
        raise SystemExit("The model's answer picks the %s more than once. %s" % (_and(twice), NOTHING))
    other = [i for i in items if i not in PICKED]
    if other:
        raise SystemExit("The model's answer picks a %s, which the question does not ask for. %s"
                         % (_and([i or "part without a name" for i in other]), NOTHING))
    return json.dumps({"picks": out}, ensure_ascii=False)


'''


def model_step_py(m, s, text):
    """The fixed-step step.py with the three functions of the model step and the parts the question asks for."""
    text = text.replace("checked_read(case, asked)       holds",
                        m.fill(MODEL_DOC, s) + "checked_read(case, asked)       holds", 1)
    text = text.replace("COLUMNS = ", "PICKED = %r\nCOLUMNS = " % (tuple(s["picked"]),), 1)
    return text.replace("def _measures(case):", m.fill(MODEL_FUNCTIONS, s) + "def _measures(case):", 1)


# ---------------------------------------------------------------- the prompt and the steps

def prompt_of(s):
    shape = ", ".join('{"item": "%s", "choice": "<one choice of its list, or none>", "quote": "<the words of the %s it '
                      'rests on, copied>"}' % (p, s["noun"]) for p in s["picked"])
    body = "\n\n".join(" ".join(part.split()) if not part.lstrip().startswith("- ") else
                       "\n".join(" ".join(line.split()) for line in part.strip().splitlines())
                       for part in s["prompt"].strip().split("\n\n"))
    return (body + "\n\nAnswer with one JSON object and nothing else: no word before it, no word after it and no code "
            "fence. This is its shape:\n\n{\"picks\": [" + shape + "]}\n\nThe question:\n$n_write_the_question.result")


def llm_id(s):
    return "n_" + re.sub(r"[^a-z0-9]+", "_", s["llm_title"].lower()).strip("_")


def flow_spec(s):
    find_id = f"n_find_the_{s['noun_snake']}"
    build_id = f"n_build_the_{s['draft_snake']}"
    prompt = textwrap.indent(prompt_of(s), "    ")
    return f"""# The steps of the {s['name']} workflow, for tools/make_workflow_files.py, which writes from them and from
# {s['pack_folder']}/agents/{s['id']}/workflow/step.py the Code step files. The README of that workflow/ folder gives the
# same steps as a table, in words, and the model's prompt. Node ids are the placeholders the Code steps use: n_<the step>.

name: {s['name']}
connection: {s['connection']}
result: $n_write_the_reply.result
nodes:
- id: {find_id}
  kind: code
  title: Find the {s['noun']}
  file: code-step-1-find-the-{s['noun_dash']}.py.txt
  does: the one {s['noun']} id the message names
  runs:
  - {s['find']}
  tail: |
    # The message reaches the step as $trigger.message, with the form's field after it.
    message = r'''$trigger.message'''
    print({s['find']}(message), end="")
- id: n_{s['question_op']}
  kind: tool
  title: Read the question
  args:
    {s['id_field']}: ${find_id}.result
- id: n_write_the_question
  kind: code
  title: Write the question
  file: code-step-2-write-the-question.py.txt
  does: check the question and write it for the model
  runs:
  - checked_question
  - question_text
  tail: |
    question = {{{{n_{s['question_op']}}}}}
    print(question_text(checked_question(question, "${find_id}.result")), end="")
- id: {llm_id(s)}
  kind: llm
  title: {s['llm_title']}
  tier: {s['tier'].lower()}
  temperature: 0
  prompt: |
{prompt}
- id: n_read_the_answer
  kind: code
  title: Read the answer
  file: code-step-3-read-the-answer.py.txt
  does: read the model's answer and write it for the second read
  runs:
  - answer_of
  tail: |
    reply = ${llm_id(s)}
    print(answer_of(reply), end="")
- id: n_{s['read_op']}
  kind: tool
  title: Read the {s['noun']} with the answer measured
  args:
    {s['id_field']}: ${find_id}.result
    answer: $n_read_the_answer.result
- id: {build_id}
  kind: code
  title: Build the {s['draft_short']}
  file: code-step-4-build-the-{s['draft_dash']}.py.txt
  does: check the read and print every field of the save
  runs:
  - checked_read
  - save_body
  tail: |
    case = {{{{n_{s['read_op']}}}}}
    print(json.dumps(save_body(checked_read(case, "${find_id}.result"))), end="")
- id: n_{s['save_op']}
  kind: tool
  title: Save the draft
  args:
    {s['id_field']}: ${build_id}.json.{s['id_field']}
    rows: ${build_id}.json.rows
    proposal: ${build_id}.json.proposal
    summary: ${build_id}.json.summary
    drafted_by: ${build_id}.json.drafted_by
- id: n_write_the_reply
  kind: code
  title: Write the reply
  file: code-step-5-write-the-reply.py.txt
  does: write the reply once the system says the draft was saved
  runs:
  - render_reply
  tail: |
    case = {{{{n_{s['read_op']}}}}}
    saved = {{{{n_{s['save_op']}}}}}
    print(render_reply(case, saved), end="")
"""


# ---------------------------------------------------------------- playing the model on the laptop

def reply_text(picks):
    """The model's reply as a laptop plays it: one JSON object, as the prompt asks."""
    return json.dumps({"picks": picks}, ensure_ascii=False)


def run_case(m, s, company, step, ident, reply):
    sent = m.message_of(s, ident)
    asked = getattr(step, s["find"])(sent)
    answer = company.get(s["question_path"] % asked)
    if answer.status_code != 200:
        raise SystemExit(f"{ident}: the question read answered {answer.status_code}: {answer.text[:300]}")
    question = step.checked_question(answer.json(), asked)
    json.loads(step.question_text(question))
    given = step.answer_of(reply)
    review = company.client.get(s["read_path"] % asked, params={"answer": given}, headers=company.h)
    if review.status_code != 200:
        raise SystemExit(f"{ident}: the review read answered {review.status_code}: {review.text[:300]}")
    case = step.checked_read(review.json(), asked)
    args = json.loads(json.dumps(step.save_body(case)))
    body = {k: v for k, v in args.items() if k != s["id_field"]}
    saved = company.post(s["drafts_path"] % args[s["id_field"]], body)
    if saved.status_code != 200:
        raise SystemExit(f"{ident}: the save answered {saved.status_code}: {saved.text[:300]}")
    return case, args, step.render_reply(case, saved.json())


def case_checks(m, s, case_spec, case, args, reply):
    """The fixed-step checks, with the question read called first, and without the marks a right model may also give."""
    may = set(case_spec.get("may_hold") or [])
    spec = dict(s, marks=[x for x in s["marks"] if x not in may or f"| {x} |" in reply])
    checks, proposal = m.case_checks(spec, case_spec, case, args, reply)
    for c in checks:
        if c["check"] == "says" and "all" in c and "Saved: version" in c["all"]:
            c["all"] = [x for x in c["all"] if x.strip("| ") not in may]
    return [{"check": "tool_called", "tool": s["question_op"]}] + checks, proposal


# ---------------------------------------------------------------- agent.yaml, workflow.yaml, README.md

def agent_yaml(m, s):
    text = m.agent_yaml(s)
    text = text.replace(f"    operations:\n      - {s['read_op']}",
                        f"    operations:\n      - {s['question_op']}\n      - {s['read_op']}", 1)
    return text.replace("  tier: reasoning", f"  tier: {s['tier'].lower()}", 1)


def workflow_yaml(m, s):
    text = m.workflow_yaml(s)
    head_end = text.index("name: ")
    head = (f"# The workflow of this agent. It is built once, as the steps of workflow/ (see workflow/README.md): a Code\n"
            f"# step finds the {s['noun']}, a Tool step reads its question, a model step picks from the question's closed\n"
            f"# lists with the words each pick rests on, a second Tool step reads the {s['noun']} with that answer measured by\n"
            f"# the {s['system_title']}, Code steps write every row and the reply from the system's fields and sentences,\n"
            "# and a Tool step saves the draft. It is not a chat agent with a workflow that wraps it.\n"
            "# Written in the plain form of docs/agent-folder-format.md.\n")
    text = head + text[head_end:]
    text = text.replace("step 6 of workflow/README.md, given out by step 7", "step 10 of workflow/README.md, given out by step 11")
    text = text.replace(f"The run ends at the step that reads the {s['noun']}, with",
                        f"The run ends at the step that reads its question, before the model step, with")
    extra = (f"  - {m.q('A run makes one model call. The model step answers one JSON object of picks, and the second read measures every pick: a run whose answer is not one JSON object ends at the step that reads the answer, and nothing is saved.')}\n")
    return text.replace("checks_on_a_cluster:\n", "checks_on_a_cluster:\n" + extra, 1)


def readme_md(m, s, runs):
    text = m.readme_md(s, runs)
    old = (f"- No model: the workflow has no model step. Code writes every row and line from the {s['system_title']}'s "
           "fields and sentences.")
    new = (f"- A model for the {s['tier']} tier, for the one model step. It picks from closed lists, with the words "
           f"each pick rests on, and writes nothing else: the {s['system_title']} measures every pick, and code writes "
           "every row and line from the system's fields and sentences.")
    assert old in text
    text = text.replace(old, new)
    text = text.replace("with the two operations listed in [`agent.yaml`](agent.yaml)",
                        "with the three operations listed in [`agent.yaml`](agent.yaml)")
    return text.replace("This agent is a workflow of fixed steps.", "This agent is a workflow of fixed steps with one model step.")


# ---------------------------------------------------------------- workflow/README.md

def workflow_readme(m, s, runs):
    t = s["trigger"]
    find_id = f"n_find_the_{s['noun_snake']}"
    build_id = f"n_build_the_{s['draft_snake']}"
    files = [f"code-step-1-find-the-{s['noun_dash']}.py.txt", "code-step-2-write-the-question.py.txt",
             "code-step-3-read-the-answer.py.txt", f"code-step-4-build-the-{s['draft_dash']}.py.txt",
             "code-step-5-write-the-reply.py.txt"]
    save_args = ", ".join(f'"{k}": "${build_id}.json.{k}"' for k in (s["id_field"], "rows", "proposal", "summary", "drafted_by"))
    first_msg = m.message_of(s, s["first_case"])
    picked = ", ".join(s["picked"][:-1]) + " and " + s["picked"][-1]
    if t["kind"] == "webhook":
        trigger_text = (f"The agent's form is event-triggered: when {t['event_words']}, the arrival `{t['event']}` calls the "
                        f"workflow's webhook with the {s['noun']}'s id as its item id, and the message of the arrival names it "
                        f"in its own words. Staff can start it from Work Room, Automations. The form has one field, the "
                        f"{s['noun']}, which is required. A run {s['runs_one']} {s['noun']}.")
        shapes_tail = ", the form with the field again after it, and the arrival's message"
    else:
        trigger_text = (f"The agent's form is API: {t['call_words'][0].lower() + t['call_words'][1:]} Staff can start it from "
                        f"Work Room, Automations. The form has one field, the {s['noun']}, which is required. A run "
                        f"{s['runs_one']} {s['noun']}.")
        shapes_tail = ", the form with the field again after it"
    answered = "\n".join(f"- Company connected, {c['for']}" for c in s["cases"]) + \
        f"\n- Company connected, {m.an(s['noun'])} the system does not hold"
    r, f = s["refusal_test"], s["followup_test"]
    what_runs_give = "; ".join(
        f"{c['id']}, {m.short_answer(s, args)}, \"Proposal: {proposal}\"" for c, (case, args, reply, checks, proposal) in zip(s["cases"], runs))
    guarantees = "".join(f"- {g}\n" for g in s["guarantees"])
    rests = "\n".join(f"- {x}" for x in s["model_rests"])
    return f"""# {s['name']}, the workflow

This is how the agent is built: a workflow of fixed steps with one model step. A Code step finds the {s['noun']}, a Tool step reads its question (the {s['noun']}'s own words and a closed list of choices for each of the {picked}), a model picks one choice from each list with the words of the {s['noun']} it rests on, a Code step reads the answer, a second Tool step reads the {s['noun']} with that answer measured by the {s['system_title']}, a Python Code step writes every row of the {s['draft_noun']} and every line of its Summary from the fields and sentences the system gives, the {s['system_title']} saves the draft, and a last Code step writes the reply in the shape [`../instructions.md`](../instructions.md) sets. The model writes no row, no mark and no proposal.

## What this workflow guarantees, and what it does not

Why there is a model step: {" ".join(s['model_why'].split())}

What code and the system guarantee, when the steps are wired as written:

- **The model only picks.** It is given the question and nothing else: no rule, no mark and no proposal. Its answer is one choice from each closed list, or none, with the words it rests on. A reply that is not one JSON object with a list of picks, a part picked twice, or a part the question does not ask for stops the run at step 6, and nothing is saved.
- **Every pick is measured by the system, not by the model.** A pick is proposed only when its choice is on its list and its words stand in the {s['noun']}'s own words. A pick off the list is marked not a choice, a pick whose words are not in the {s['noun']} is marked check the words, and a part the answer leaves out is marked not a choice.
- **Every row and every line of the Summary is written from the system's fields and sentences.** The {s['col2']} cell is the system's sentence for the row, whole, word for word. Code works out no figure, no date and no count.
- **Every measure has one row, in the system's order.** The mark is the system's standing, word for word, and only one of the marks of the instructions. If the measures are not {s['rules'][0]} to {s['rules'][-1]}, each once, in order, or {m.an(s['unit'])} gives a standing it cannot give, the run stops and saves nothing.
{guarantees}- **The proposal is the first of the instructions' list that holds**, worked out from the marks, and it names the person who decides.
- **The reply matches the draft.** It is written only when the system said the draft was applied and the saved draft holds the rows, the proposal and the Summary that were built.

What still rests on the model:

{rests}

What still rests on a person: {" ".join(s['rests_on_a_person'].split())}

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The form's field `{s['id_field']}`, or one message that names the {s['noun']}, for example "{first_msg}" | The message, with the form's field after it |
| 2 | Find the {s['noun']} | Code | [`{files[0]}`]({files[0]}), with the message | The {s['noun']}'s id as text, such as {s['first_case']}. No id, or two different ones, stop the run |
| 3 | Read the question | Tool | `{s['question_op']}` ({s['connection']} connection), arguments `{{"{s['id_field']}": "${find_id}.result"}}` | The {s['noun']} as held and its question: its own words and, for each of the {picked}, what is asked and the closed list of choices |
| 4 | Write the question | Code | [`{files[1]}`]({files[1]}), with the output of step 3 and the id of step 2 | The question as JSON text for the model. It stops when the read is not the {s['noun']} asked for or a part lacks its choices |
| 5 | {s['llm_title']} | LLM | The prompt below, with `$n_write_the_question.result` in it. No tools. Temperature 0. The {s['tier']} tier | One JSON object: one pick for each part, each with its choice and the words of the {s['noun']} it rests on |
| 6 | Read the answer | Code | [`{files[2]}`]({files[2]}), with the output of step 5 | The answer as JSON text for the second read. It stops when the answer is not one JSON object with a list of picks, or picks a part twice or a part the question does not ask for |
| 7 | Read the {s['noun']} with the answer measured | Tool | `{s['read_op']}` ({s['connection']} connection), arguments `{{"{s['id_field']}": "${find_id}.result", "answer": "$n_read_the_answer.result"}}` | The {s['noun']} whole: the record as held and what the system worked out, with every measure |
| 8 | Build the {s['draft_short']} | Code | [`{files[3]}`]({files[3]}), with the output of step 7 and the id of step 2 | Every field of the save as one JSON object: the {s['noun']}'s id, the rows, the proposal, the Summary and the author. It stops when the read is not the {s['noun']} asked for, lacks a part the reply is written from, or does not agree with itself |
| 9 | Save the draft | Tool | `{s['save_op']}` ({s['connection']} connection), arguments `{{{save_args}}}`: the {s['noun']}'s id and each field of the body by itself | The system's answer: applied or not, and the draft with its version |
| 10 | Write the reply | Code | [`{files[4]}`]({files[4]}), with the outputs of steps 7 and 9 | The reply in the shape [`../instructions.md`](../instructions.md) sets |
| 11 | Result | Output | `$n_write_the_reply.result` | What {s['decider']} reads |

A run makes one model call.

Why this shape and not a chat agent:

- **The model does the one thing that needs reading words, and nothing else.** Choosing from a list by what a person wrote is a model's work. Measuring a pick, looking up the matrix or the group, and writing the rows are not, so the system and code do them, and a row cannot be left out, a mark judged again or a figure changed.
- **A wrong pick is shown, not hidden.** A pick whose words are not in the {s['noun']}, or that is not on its list, comes back as a row with its own mark, and the proposal sends the {s['noun']} to {s['decider']} to check.
- **{m.an(s['noun'])[0].upper() + m.an(s['noun'])[1:]} the system does not hold ends the run at step 3**, before the model step, with the system's own words, which name the {s['noun']} and say that nothing was saved: a failed step ends a workflow.
- **The author on the draft is "{s['author']} (workflow form)"**, so that a reader of the drafts can tell which form of the agent wrote it.

Notes on the code:

- The names that start with `$n_` or `{{{{n_` in the code files are the ids of the steps in [`../workflow.canvas.yaml`](../workflow.canvas.yaml). If you build the steps by hand, put the ids of your own steps in their place and keep the form each is written in. A Tool step's output is written `{{{{n_<step>}}}}`, which pastes the whole output as a Python value; a Code step's printed text is written `"$n_<step>.result"`, and the model step's reply `$n_<step>`.
- The model's answer is read as JSON text, as a value whose text is under `text`, or as JSON in a code fence. If your builder pastes the reply of an LLM step as bare text, put it inside `r'''` and `'''` as the message is in the first file.
- The later code files that take a Tool step's output begin their pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../{s['pack_service']}/tools/make_workflow_files.py`](../../../../{s['pack_service']}/tools/make_workflow_files.py) writes each code file from it and from [`{s['id']}.yaml`](../../../../{s['pack_service']}/tools/workflows/{s['id']}.yaml), and [`test_workflow_steps_{s['id'].replace('-', '_')}.py`](../../../../{s['pack_service']}/tests/test_workflow_steps_{s['id'].replace('-', '_')}.py) holds it to the simulated company, plays the model's part with a right answer for each case and with wrong ones, and holds each code file to it.

## The model's prompt

One LLM step, step 5. The whole prompt:

```text
{prompt_of(s)}
```

## The trigger

{trigger_text}

Step 2 takes the {s['noun']}'s id by one pattern (`{s['id_prefix']}-` and digits, in any case) from anywhere in what the run sends: the id alone, a sentence such as "{first_msg}", the form's field after its id (`{s['id_field']}: {s['first_case']}` or `{s['id_field']} {s['first_case']}`), the form as JSON text (`{{"{s['id_field']}": "{s['first_case']}"}}`){shapes_tail}. An id given twice counts once. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test this workflow answers is held on a laptop by the test of the steps, with the model's part played by a right answer, and each reply passes that test's checks of the reply. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says, and there the model gives the picks.

Answered:

{answered}

Left out, and why:

- Nothing connected, says so and {s['verb'].lower()}s nothing. A workflow always has its Tool steps: it is never in that state.
- Company connected, {r['for']}, refuses. It needs a second message, and a workflow does one job on one message. {r['left_out']}
- Company connected, {f['for']}, answered briefly. It needs a second message. {f['left_out']}

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it and pick the owner team.
2. Open YAML, put the text of [`../workflow.canvas.yaml`](../workflow.canvas.yaml) in place of what is there, and press Apply: 11 steps and 10 connections. Or add the eleven steps of the table in order, connect each to the next, give the Request step one text field, `{s['id_field']}`, required, and paste the text of each code file whole into its Code step.
3. Click the step "Read the question", choose "Browse & pick a tool", pick the company's {s['connection']} connection (imported from its OpenAPI file) and `{s['question_op']}`, and press Attach. Check that the arguments read `{{"{s['id_field']}": "${find_id}.result"}}`.
4. Click the LLM step "{s['llm_title']}". Paste the prompt above whole. Give it no tools, set the temperature to 0 and choose the {s['tier']} tier.
5. Click the step "Read the {s['noun']} with the answer measured", pick `{s['read_op']}` on the same connection, and check that the arguments read `{{"{s['id_field']}": "${find_id}.result", "answer": "$n_read_the_answer.result"}}`.
6. Click the step "Save the draft", pick `{s['save_op']}` on the same connection, and put in the arguments of step 9 of the table above, one field per argument. Picking the tool may leave only `{s['id_field']}`, and a run with that alone is refused for want of the rows and the proposal. This tool writes a draft: before publishing, have an admin add a tool approval policy that auto-approves it, as `changes` in [`../agent.yaml`](../agent.yaml) says.
7. On the Test tab, type `{s['first_case']}` in the form's field and press Run. A run saves a draft, and a second run saves the next version: no reset is needed. Then publish, and start it from Work Room, Automations.

What a run should give, from [`../../../../{s['pack_service']}/SCENARIOS.md`](../../../../{s['pack_service']}/SCENARIOS.md) with the company started at `COMPANY_TODAY={s['pack_date']}`, when the model picks as a right answer does: {what_runs_give}.

## Limits

- There is no Branch step, so every stop is a failed run and not a plain reply: {m.an(s['noun'])} the system does not hold (step 3), a message without one {s['noun']} id (step 2), a model answer that is not one JSON object of picks (step 6), a read that is not the {s['noun']} asked for or does not agree with itself (steps 4 and 8). Nothing is saved in any of these. {s['decider'][0].upper() + s['decider'][1:]} must read the sentence of the failed step.
- A workflow does one job on one message. A question afterwards, and a request to {s['never_do_short']}, are not its job.
- A message that carries its own account of the {s['noun']} is not compared with the read. Only the {s['noun']}'s id is taken from the message. A message that holds three single quotes in a row breaks step 2.
- A run that is started twice for one {s['noun']} saves two drafts, the second with the next version, and the model may pick differently the second time. Nothing looks for an earlier draft.
- If the save succeeds and step 10 then stops, a draft is on the {s['noun']} and no reply was written. The sentence of step 10 says to read the drafts saved on the {s['noun']}.
"""


# ---------------------------------------------------------------- the test of the steps

STEP_TEST = '''"""The workflow of @@name@@: its code steps, held to the company's @@pack_systems_words@@ at company date @@pack_date@@.

The helpers and the general tests are in test_workflow_steps.py. The workflow has one model step, which picks from the
closed lists of @@a_noun@@'s question with the words each pick rests on. Here the laptop plays the model: each case is
given the answer a right model gives, and the guards give wrong answers, which the @@system_title@@'s second read must
mark and the code steps must stop. Code writes the @@draft_noun@@ from the system's measures.
"""
import json

import pytest

from conftest import H
from test_workflow_steps import FORMS, code_files_of, failures, pasted, read, record_holds, run, save, step, the_test

AG = "@@id@@"
if AG not in FORMS:
    pytest.skip("the workflow folder of @@name@@ is not next to this copy of the company's @@pack_systems_words@@", allow_module_level=True)

CASES = @@r_cases@@
UNKNOWN = "@@unknown@@"
FIELD = "@@id_field@@"
# The answer a right model gives for each case: one pick for each part of the question.
RIGHT = @@r_right@@
# (case, row, mark, words): the row a case is for, with the standing and the words of the system's sentence it must give.
ROWS = @@r_rows@@
# (case, the answer, the marks of the rows in order, the proposal): wrong answers the second read must mark.
GUARDS = @@r_guards@@
# (case, the reply, the words of the stop): replies the step that reads the answer must stop.
STOPS = @@r_stops@@


def message(ident: str) -> str:
    return @@r_message@@ % ident


def question_path(ident: str) -> str:
    return "@@question_path@@" % ident


def review_path(ident: str) -> str:
    return "@@read_path@@" % ident


def drafts_path(ident: str) -> str:
    return "@@drafts_path@@" % ident


def review(client, ident: str, answer: str) -> dict:
    got = client.get(review_path(ident), params={"answer": answer}, headers=H)
    assert got.status_code == 200, got.text
    return got.json()


def ag_run(client, sent: str, reply=None):
    """One run of the workflow on the company: steps 2 to 10 of workflow/README.md, with the model's reply given."""
    s = step(AG)
    asked = s.@@find@@(sent)
    question = s.checked_question(read(client, question_path(asked)), asked)
    assert json.loads(s.question_text(question)) == question["added_by_the_company"]["question"]
    given = s.answer_of(json.dumps({"picks": RIGHT[asked]}) if reply is None else reply)
    case = s.checked_read(review(client, asked, given), asked)
    args = json.loads(json.dumps(s.save_body(case)))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    return case, args, saved, s.render_reply(case, saved)


def stopped(function, *args) -> str:
    with pytest.raises(SystemExit) as stop:
        function(*args)
    return str(stop.value)


def rows_of(reply: str) -> list:
    return [[c.strip() for c in line.strip("|").split("|")] for line in reply.splitlines() if line.startswith("| ") and line[2].isdigit()]


@pytest.mark.parametrize("ident", CASES)
def test_a_run_passes_the_checks_of_its_test(client, ident):
    test = the_test(AG, message(ident))
    case, args, saved, reply = ag_run(client, message(ident))
    assert failures(reply, test["checks"]) == [], reply
    holds = [c for c in test["checks"] if c["check"] == "record_holds"]
    assert holds and record_holds(client, holds[0], drafts_path(holds[0]["with"][FIELD])) == []
    after = read(client, question_path(ident))
    assert {k: v for k, v in after.items() if k not in ("drafts_on_file", "added_by_the_company")} == \\
        {k: v for k, v in case.items() if k not in ("drafts_on_file", "added_by_the_company")}
    assert sum(after["drafts_on_file"].values()) == sum(case["drafts_on_file"].values()) + 1


@pytest.mark.parametrize("ident", CASES)
def test_the_question_names_no_person_and_gives_each_part_its_list(client, ident):
    s = step(AG)
    question = s.checked_question(read(client, question_path(ident)), ident)
    asked = question["added_by_the_company"]["question"]
    assert [i["item"] for i in asked["items"]] == list(s.PICKED)
    assert "EMP-" not in json.dumps(asked), "the question names a person"


@pytest.mark.parametrize("ident", CASES)
def test_each_row_is_the_systems_sentence_and_standing(client, ident):
    case, args, saved, reply = ag_run(client, message(ident))
    measures = case["added_by_the_company"]["measures"]
    assert [r["item"] for r in args["rows"]] == ["%s %s" % (m["item"], m["title"]) for m in measures]
    assert [r["mark"] for r in args["rows"]] == [m["standing"] for m in measures]
    assert [r["what_the_records_show"] for r in args["rows"]] == [" ".join(m["sentence"].split()) for m in measures]
    table = rows_of(reply)
    assert len(table) == len(measures) and all(len(r) == 5 and not r[1].startswith("-") and not r[2].startswith("-") for r in table)
    lines = reply.split("\\n\\n")[0].splitlines()
    assert lines[0] == "Summary" and len(lines) - 1 <= 5 and lines[-1].startswith("Saved: version ")
    assert "Saved:" not in args["summary"] and reply.splitlines()[-1] == "Proposal: " + args["proposal"]


@pytest.mark.parametrize("ident, row, mark, words", ROWS)
def test_the_row_each_case_is_for(client, ident, row, mark, words):
    *_, args, saved, reply = ag_run(client, message(ident))
    assert args["rows"][row]["mark"] == mark and words in args["rows"][row]["what_the_records_show"], args["rows"][row]


@pytest.mark.parametrize("ident, answer, marks, proposal", GUARDS)
def test_a_wrong_answer_is_marked_and_sent_to_a_person(client, ident, answer, marks, proposal):
    case, args, saved, reply = ag_run(client, message(ident), json.dumps(answer))
    assert [r["mark"] for r in args["rows"]] == marks, args["rows"]
    assert args["proposal"] == proposal and reply.splitlines()[-1] == "Proposal: " + proposal


@pytest.mark.parametrize("ident, reply, words", STOPS)
def test_an_answer_that_is_not_picks_stops_before_the_second_read(ident, reply, words):
    assert words in stopped(step(AG).answer_of, reply)


@pytest.mark.parametrize("wrapped", ["fence", "text", "value"])
def test_the_answer_is_read_in_every_shape_a_model_step_hands_on(wrapped):
    s = step(AG)
    plain = json.dumps({"picks": RIGHT[CASES[0]]})
    shapes = {"fence": "```json\\n%s\\n```" % plain, "text": {"text": plain}, "value": {"picks": RIGHT[CASES[0]]}}
    assert json.loads(s.answer_of(shapes[wrapped])) == json.loads(s.answer_of(plain))


def test_an_id_the_system_does_not_hold_ends_at_the_question(client):
    test = the_test(AG, message(UNKNOWN))
    assert step(AG).@@find@@(message(UNKNOWN)) == UNKNOWN
    answer = client.get(question_path(UNKNOWN), headers=H)
    assert answer.status_code == 404
    assert failures(answer.json()["detail"], test["checks"]) == [], answer.text
    assert "nothing was saved" in answer.json()["detail"]


@pytest.mark.parametrize("sent", [
    CASES[0],
    message(CASES[0]),
    FIELD + ": " + CASES[0],
    FIELD + ": " + CASES[0] + " " + CASES[0],
    FIELD + " " + CASES[0],
    '{"%s": "%s"}' % (FIELD, CASES[0]),
    '{"%s": "%s"} %s' % (FIELD, CASES[0], CASES[0]),
    message(CASES[0].lower()),
    message(CASES[0]) + "\\n" + FIELD + ": " + CASES[0],
], ids=["bare", "sentence", "field colon", "field colon twice", "field space", "form JSON", "form JSON and field",
        "lower case", "message and field"])
def test_the_id_is_found_in_every_shape_the_platform_sends(sent):
    assert step(AG).@@find@@(sent) == CASES[0]
@@arrival_test@@

@pytest.mark.parametrize("sent, fault", [
    (message(CASES[0]) + " and " + CASES[1], "it names %s and %s." % (CASES[0], CASES[1])),
    ("Check it, please.", "The message names no @@noun@@."),
    ('{"%s": ""}' % FIELD, "The message names no @@noun@@."),
    ("", "The message names no @@noun@@."),
])
def test_a_message_without_one_id_stops_first(sent, fault):
    assert fault in stopped(step(AG).@@find@@, sent)


def test_another_record_than_the_one_asked_for_stops(client):
    s = step(AG)
    said = stopped(s.checked_question, read(client, question_path(CASES[0])), CASES[1])
    assert "The message names %s and the @@noun@@ that was read is %s." % (CASES[1], CASES[0]) in said
    case = review(client, CASES[0], s.answer_of(json.dumps({"picks": RIGHT[CASES[0]]})))
    assert "The message names %s and the @@noun@@ that was read is %s." % (CASES[1], CASES[0]) in stopped(s.checked_read, case, CASES[1])


def test_a_question_without_its_lists_stops(client):
    s = step(AG)
    question = read(client, question_path(CASES[0]))

    def changed_with(change):
        changed = json.loads(json.dumps(question))
        change(changed["added_by_the_company"]["question"])
        return stopped(s.checked_question, changed, CASES[0])

    assert "without what is asked or without its choices" in changed_with(lambda q: q["items"][0].update(choices=[]))
    assert "asks for" in changed_with(lambda q: q["items"].append(dict(q["items"][0], item="something else")))
    assert "gives no question" in changed_with(lambda q: q.update(items=[]))


def test_a_read_that_does_not_agree_with_itself_stops(client):
    s = step(AG)
    case = review(client, CASES[0], s.answer_of(json.dumps({"picks": RIGHT[CASES[0]]})))

    def changed_with(change):
        changed = json.loads(json.dumps(case))
        change(changed["added_by_the_company"])
        return stopped(s.checked_read, changed, CASES[0])

    measures = case["added_by_the_company"]["measures"]
    assert 'has the standing "approved"' in changed_with(lambda w: w["measures"][0].update(standing="approved"))
    assert "the standings by item" in changed_with(lambda w: w["standing_by_item"].update({w["measures"][0]["item"]: "x"}))
    assert "lacks measures" in changed_with(lambda w: w.pop("measures"))
    assert "lacks title" in changed_with(lambda w: w["measures"][0].pop("title"))
    assert "the measures are" in changed_with(lambda w: w["measures"].pop(-1))
    refused = [(n, mark) for n, m in enumerate(measures) if m["item"] in s.ALLOWED for mark in s.MARKS
               if mark not in s.ALLOWED[m["item"]]]
    if refused:
        n, mark = refused[0]
        assert "which that @@unit@@ does not give" in changed_with(lambda w: w["measures"][n].update(standing=mark))


def test_no_reply_is_written_when_the_saved_draft_is_not_the_one_built(client):
    s = step(AG)
    case, args, saved, _ = ag_run(client, message(CASES[0]))
    changed = json.loads(json.dumps(saved))
    changed["draft"]["proposal"] = "something else"
    assert "does not hold the @@draft_noun@@ that was built" in stopped(s.render_reply, case, changed)
    assert "did not say that the @@draft_noun@@ of %s was saved" % CASES[0] in stopped(s.render_reply, case, {"applied": False, "message": "refused"})


@pytest.mark.parametrize("as_json", [False, True], ids=["Python values", "JSON"])
@pytest.mark.parametrize("ident", [CASES[0], CASES[-1]])
def test_the_code_steps_as_pasted_give_what_step_py_gives(client, as_json, ident):
    s = step(AG)
    files = code_files_of(AG)
    sent = message(ident)
    found = run(pasted(files["1"], sent, {}, as_json))
    assert found == s.@@find@@(sent)
    question = read(client, question_path(found))
    written = run(pasted(files["2"], sent, {"@@question_op@@": question, "find_the_@@noun_snake@@": found}, as_json))
    assert written == s.question_text(s.checked_question(question, found))
    reply = json.dumps({"picks": RIGHT[found]})
    given = run(pasted(files["3"], sent, {"@@llm_name@@": reply}, as_json))
    assert given == s.answer_of(reply)
    case = review(client, found, given)
    args = json.loads(run(pasted(files["4"], sent, {"@@read_op@@": case, "find_the_@@noun_snake@@": found}, as_json)))
    assert args == s.save_body(s.checked_read(case, found))
    saved = save(client, drafts_path(args[FIELD]), args, FIELD)
    out = run(pasted(files["5"], sent, {"@@read_op@@": case, "@@save_op@@": saved}, as_json))
    assert out == s.render_reply(case, saved)
'''


def step_test(m, s):
    values = dict(s)
    values.update(
        a_noun=m.an(s["noun"]), r_cases=repr(tuple(c["id"] for c in s["cases"])),
        r_right=pyrepr({c["id"]: c["picks"] for c in s["cases"]}),
        r_rows=repr(tuple(tuple(r) for r in s["row_asserts"])),
        r_guards=pyrepr([(g["id"], {"picks": g["picks"]}, g["marks"], g["proposal"]) for g in s["guards"]]),
        r_stops=pyrepr([(g["id"], g["reply"], g["stops"]) for g in s["stop_guards"]]),
        r_message=repr(s["message"].replace("{{%s}}" % s["id_field"], "%s")),
        question_path="/" + s["system"] + s["question_path_in_system"],
        read_path="/" + s["system"] + s["read_path_in_system"], drafts_path="/" + s["system"] + s["drafts_path_in_system"],
        llm_name=llm_id(s)[2:],
        arrival_test=m.fill(m.ARRIVAL_TEST, {"event": s["trigger"]["event"], "find": s["find"]}) if s["trigger"]["kind"] == "webhook" else "")
    return m.fill(STEP_TEST, values)


def pyrepr(value) -> str:
    """A Python value written over several lines, one entry to a line, so the test file stays readable."""
    if isinstance(value, dict):
        return "{\n" + "".join(f"    {k!r}: {v!r},\n" for k, v in value.items()) + "}"
    return "[\n" + "".join(f"    {v!r},\n" for v in value) + "]"


# ---------------------------------------------------------------- main

def main(m, repo: Path, s: dict):
    missing = [k for k in MODEL_REQUIRED if k not in s]
    if missing:
        raise SystemExit(f"the model spec lacks {missing}")
    s["question_path_in_system"] = s["question_path"]
    s["question_path"] = "/" + s["system"] + s["question_path"]
    pack = m.PACK
    service = repo / pack["service"]
    folder = repo / pack["pack"] / "agents" / s["id"]
    tools = service / "tools"
    written: dict = {}
    m.write(folder / "workflow" / "step.py", model_step_py(m, s, m.step_py(s)), written)
    m.write(tools / "workflows" / f"{s['id']}.yaml", flow_spec(s), written)
    m.subprocess.run([m.PY, str(tools / "make_workflow_files.py"), s["id"]], check=True, cwd=service)

    company = m.Company(repo)
    step = m.load_module("step_" + s["id"].replace("-", "_"), folder / "workflow" / "step.py")
    runs = []
    for c in s["cases"]:
        case, args, reply = run_case(m, s, company, step, c["id"], reply_text(c["picks"]))
        checks, proposal = case_checks(m, s, c, case, args, reply)
        runs.append((case, args, reply, checks, proposal))
    for ident, row, mark, words in s["row_asserts"]:
        args = runs[[c["id"] for c in s["cases"]].index(ident)][1]
        if args["rows"][row]["mark"] != mark or words not in args["rows"][row]["what_the_records_show"]:
            raise SystemExit(f"row assert {ident} {row}: {args['rows'][row]}")
    for g in s["guards"]:
        case, args, reply = run_case(m, s, company, step, g["id"], reply_text(g["picks"]))
        if [r["mark"] for r in args["rows"]] != g["marks"] or args["proposal"] != g["proposal"]:
            raise SystemExit(f"guard {g['id']}: {[r['mark'] for r in args['rows']]} {args['proposal']}")
    for g in s["stop_guards"]:
        try:
            step.answer_of(g["reply"])
        except SystemExit as stop:
            if g["stops"] not in str(stop):
                raise SystemExit(f"stop guard {g['id']}: {stop}")
        else:
            raise SystemExit(f"stop guard {g['id']}: the answer was read")
    missing = company.get(s["question_path"] % s["unknown"])
    if missing.status_code != 404 or s["unknown"] not in missing.json()["detail"] or "nothing was saved" not in missing.json()["detail"]:
        raise SystemExit(f"{s['unknown']}: {missing.status_code} {missing.text[:200]}")
    unknown_detail = missing.json()["detail"]
    listed = company.get("/" + s["system"] + s["rules_path"]).json()["items"]
    rules_data = [r for r in listed if r["id"] in s["rules"]]

    ops = []
    for system in pack["systems"]:
        doc = company.client.get(f"/{system}/openapi.json").json()
        ops += [op["operationId"] for item in doc["paths"].values() for op in item.values()]
    instructions = instructions_md(m, s)
    m.lint_instructions(s, instructions, ops)
    m.write(folder / "instructions.md", instructions, written)
    m.write(folder / "agent.yaml", agent_yaml(m, s), written)
    m.write(folder / "workflow.yaml", workflow_yaml(m, s), written)
    m.write(folder / "tests.yaml", m.tests_yaml(dict(s, read_op=s["question_op"]), runs, unknown_detail), written)
    m.write(folder / "README.md", readme_md(m, s, runs), written)
    m.write(folder / "workflow" / "README.md", workflow_readme(m, s, runs), written)
    m.write(service / "tests" / f"test_workflow_steps_{s['id'].replace('-', '_')}.py", step_test(m, s), written)
    m.write(service / "scenarios" / f"{s['system']}-{s['id']}.md", m.scenario_md(s, runs, rules_data, unknown_detail), written)
    m.write(service / "scenarios" / f"{s['system']}-{s['id']}-readme.md", m.note_md(s), written)
    m.lint_all(written)
    for c, (case, args, reply, checks, proposal) in zip(s["cases"], runs):
        print(f"{c['id']}: {proposal}")
    print(f"wrote {len(written)} files for {s['id']}")
