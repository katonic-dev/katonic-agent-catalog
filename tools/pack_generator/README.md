# The pack generator

A department pack is two folders. The pack, such as `it/`, holds one folder for each agent. The pack's service, such
as `demo-company-it/`, is the part of the simulated company that those agents read and save to.

In a generated pack no agent folder is written by hand. For each agent you write three things:

1. **The records** the agent reads, as a seed part of one of the service's systems.
2. **The reads and the save** of those records, as a part of the same system.
3. **A spec**: one YAML file that says what the agent is, what it says and what it must never do.

The generator writes the rest: the agent's folder, its workflow, its tests and its sections of the pages. Then it runs
every case of the spec through the workflow's own code on the simulated company, and stops if a reply is not what the
spec says. So a spec that generates is an agent whose answers are already proved against the records.

| File | What it does |
|---|---|
| `make_agent.py` | Writes one agent from its spec and proves it |
| `model_kind.py` | The model-step form of an agent. `make_agent.py` hands a spec with `kind: model` to it |
| `regen_all.py` | Writes every agent of a pack again, then every page that is written from the agents |
| `make_pack_index.py` | Writes the pack's index page, `<pack>/README.md` |
| `new_pack.py` | Starts a new pack: the frame of its service, ready for its first agent |
| `free_prefixes.py` | Says which record-id prefixes no service of the company uses yet |
| `example/` | The smallest pack there can be: a start file, and the three files of one agent |

The scripts need Python 3.11 or later and the packages of a service:
`pip install -r demo-company-it/requirements-dev.txt`. Run them from the root of the repo.

## What a generated agent does

It reads one record, writes one row for each thing the system measured, saves the result as a draft and returns it. A
named person decides what happens next. No agent approves, grants, closes, buys, sends or deletes.

The system does the measuring. Each read gives the record as it is held and, under `added_by_the_company`, what the
system worked out: one measure for each rule or item, with a standing, a sentence and a source. The workflow's code
copies them: the standing is the row's mark and the sentence is the row's text, word for word. Code works out no figure,
no date and no count, so a row cannot say what the records do not.

There are two forms.

- **Fixed steps.** Six steps: the request, code that finds the record's id in the message, a tool step that reads the
  record, code that builds the draft, a tool step that saves it, and code that writes the reply. There is no model step.
- **A model step.** Eleven steps: the same, with a model in the middle. Use it when part of the job is reading text.
  The model picks one choice from each closed list the system gives, and copies the words of the record its pick rests
  on. A second read has the system measure every pick. The model writes no row, no mark and no proposal.

## Add an agent to a pack

The example pack's one agent, Overdue Document Loan List, is the shortest worked case: `example/seed_library_loans.py`,
`example/library_loans.py` and `example/overdue-document-loan-list.yaml`. The IT pack holds 36 more, in
`demo-company-it/company_it/` and `demo-company-it/tools/specs/`.

### 1. The seed part

`<service>/<package>/seed_<system>_<part>.py`. A part is found by its file name; no list names it.

- `build(today)` returns the record sets the part holds, each a dict of records by id. A set's name starts with two
  letters for its system: `lb_loans`.
- `counts(d)`, if the part gives one, adds its counts to the landing page.
- `EVENTS`, if the part gives it, names the arrivals the part can simulate: `{"loan-check": _arrive}`. The maker adds
  one new record and returns its id and a sentence. `POST /admin/simulate/loan-check` on the service calls it, and that
  is what starts an event-triggered agent.

The tests of the service hold the data to these rules:

- **Every date is built from the company date.** Write `d_ago(today, 12)`, never a date. The same company date gives
  the same data, and another date moves every date with it.
- **No text counts time or names a weekday.** No "yesterday", "last week", "3 days ago" or "Monday" in a record. A
  record holds dates; the system part writes the sentence that counts the days.
- **Nothing real is named.** No real product, vendor, company or person. `REAL_NAMES` in `tests/test_api.py` is the
  list the test reads; add the names of the department's own field to it.
- **A record id is a prefix of two to four capital letters, a hyphen and the rest**: `ZZL-501`. No id is held by two
  record sets, and no id and no prefix by two services of the company. `free_prefixes.py` says which are free.
- **People come from the register.** A record names an employee by id, `EMP-3025`, and the system part writes the name
  with `named(d, id)`. The register is the company's and is the same in every service: a service adds only the people
  listed in its `seed_register.py`, and no entity, department, cost centre or grade.

`seed_common.py` has the helpers for dates (`d_ago`, `at`, `days_between`, `working_days_after`, `long_date` and
others) and for figures (`percent`, `usd`).

### 2. The system part

`<service>/<package>/systems/<system>_<part>.py`, with one function, `install(app, ctx)`. It is found by its file name
too. It registers, with `reg(app, method, path, operation, summary, description)`:

- **The read of one record, whole.** One call gives everything the reply is written from.
- **The rules**, where the agent checks rules: one read of their ids, titles and words.
- **The drafts.** `draft_operations(...)` registers the list of the drafts saved on a record and the save of a new one.
  The save keeps a draft and changes nothing else.

The read is held, by the code the generator writes, to this shape:

```python
{**received_only(record, DRAFTS),
 "added_by_the_company": worked(long_date(today), facts, measures, shelf=shelf)}
```

- `facts` is a list of `(label, value)` pairs. They open the reply's summary.
- `measures` holds one `measure(item, title, standing, sentence, source)` for each row, in the order of the rows.
  `standing` is one of the spec's `marks`, word for word. `sentence` is the whole text of the row.
- Where the spec lists `rules`, the measures are those rules, each once, in order, and a rule gives only the
  standings the spec's `allowed` names for it.
- An id the system does not hold answers 404, and the answer holds the id and the words "nothing was saved". Raise
  `not_found(kind, ident, hint)` with a hint that ends "Nothing else was looked up and nothing was saved."

Where a row sits exactly on a limit, the sentence says so and says which side it falls on. A case of the spec proves
it: the example's `ZZC-7002` is a document lent exactly 30 days before.

The tests of the service hold the operations to these rules:

- An operation's name is words of small letters joined by underscores, `get_loan_check_review`, and no two operations
  of the service share a name.
- A description is written for a model that has never seen the system: what the call returns, field by field, and what
  it does not do. It is longer than 60 characters.
- The summary of a GET ends with no mark. The summary of a POST ends with `(draft)`, `(change)` or `(reads only)`.
- Every operation is also an MCP tool of its system, with no more work.

### 3. The spec

`<service>/tools/specs/<agent>.yaml`. The file's name is the agent's id. [The fields](#the-spec-field-by-field) are
below.

### 4. The index

In `<service>/tools/pack.yaml`, add the agent's id to its area under `index.areas`. An agent folder that no area lists
stops the index.

### 5. Generate

```
python tools/pack_generator/make_agent.py demo-company-example/tools/specs/overdue-document-loan-list.yaml
python tools/pack_generator/regen_all.py demo-company-example --pages
```

The first command writes the agent and prints the proposal each case ends on. The second writes the pages again:
`SCENARIOS.md` and `README.md` of the service, the canvas of each workflow, `BUILD-ON-A-CLUSTER.md` and the index of the
pack. `regen_all.py <service>` with no more words does both for every spec of the pack.

Commit the seed part, the system part, the spec and everything the two commands wrote. Never edit a written file: change
the spec or the records, and generate again.

## What the generator writes

| Where | What |
|---|---|
| `<pack>/agents/<agent>/agent.yaml` | The agent: its type, its form, the system it needs, what it stops for |
| `<pack>/agents/<agent>/instructions.md` | The instructions, for a platform that runs the agent as a chat agent |
| `<pack>/agents/<agent>/tests.yaml` | The tests, with checks taken from the replies the steps gave |
| `<pack>/agents/<agent>/README.md` | The agent's page: what it does, what it does not, cases to try |
| `<pack>/agents/<agent>/workflow.yaml` | The workflow: its trigger, its form, what a real run must show |
| `<pack>/agents/<agent>/workflow/` | `step.py`, the code of every code step, and a page that builds the workflow by hand |
| `<pack>/agents/<agent>/workflow.canvas.yaml` | The workflow as a canvas a platform imports |
| `<service>/tools/workflows/<agent>.yaml` | The steps, for `make_workflow_files.py` |
| `<service>/tests/test_workflow_steps_<agent>.py` | The tests of the steps on the simulated company |
| `<service>/scenarios/<system>-<agent>.md` | The agent's section of `SCENARIOS.md`, and beside it its note for `README.md` |

## The spec, field by field

Every field is text unless it says otherwise. A sentence field is written as it will be read, with its full stop. The
example's spec shows each one filled in.

### What the agent is

| Field | What it holds |
|---|---|
| `id`, `name` | The folder's name and the agent's name: `overdue-document-loan-list`, Overdue Document Loan List |
| `kind` | `model` for the model-step form. Leave it out for fixed steps |
| `area` | The area of the pack's index the agent stands under |
| `system` | The key of the system it reads, one of `systems` in `pack.yaml` |
| `summary` | Two or three sentences for `agent.yaml`: what it reads, against what, for whom, and what it never does |
| `index_line` | One sentence, with no full stop, for the pack's index |
| `started_by` | What starts a run, as a phrase: "The document library, when the monthly loan check of a shelf finishes" |
| `trigger` | `kind: webhook` with `event` (the arrival's name in the seed part's `EVENTS`), `event_words` (when it arrives, as a clause) and `first_arrival` (the id the first simulated arrival gets). The other kinds are `call`, with `call_words`, and `clock`, with `schedule`, `clock_words` and `real_start` |
| `result_goes_to` | Who gets the result and where: "The records keeper, in Work Room" |
| `needs_label`, `needs_comment` | What the agent needs the system for, in one line, and a short comment on why one read is enough. The comment has a default |
| `servers` | Optional. The Catalog servers that can meet the need where the company keeps the records in one of them: a list, each with `id`, `label` and `met_by` (the servers' names). Each is written to `agent.yaml` as a need of the kind `server` that is not required |
| `flow_summary` | One sentence on what a run does, for `workflow.yaml` |
| `connection` | The name of the platform connection, if it is not the system's key |

### The record, the calls and the draft

| Field | What it holds |
|---|---|
| `noun`, `noun_short` | What the record is called, in full and in short: loan check, check |
| `id_field`, `id_prefix` | The form's field and the prefix of the record's id: `loan_check_id`, `ZZC`. The id is found in the message by the prefix and digits; give `id_pattern` if the record's ids have another shape |
| `form_label`, `message` | The label of the form's one field, and the message a run sends, with the field in double braces |
| `read_op`, `read_path` | The read: its operation and its path in the system, with `%s` where the id stands |
| `save_op`, `list_op`, `drafts_path` | The save, the list of drafts, and their path |
| `rules_path` | The path of the rules read |
| `draft_noun`, `draft_short` | What the draft is called: call back list, list |
| `as_held` | How the record is said to be kept: "as held", "as made", "as filed" |
| `verb`, `runs_one` | The verb of the job and the phrase of one run: List, "lists the loans of one". The defaults are Check and "checks one" |
| `system_title`, `not_connected` | The system in a sentence, and the whole sentence the agent says when the system is not connected |

### The rows, the marks and the proposal

| Field | What it holds |
|---|---|
| `columns` | The two column titles between `#` and `Source`: `[Loan, What the records show]` |
| `unit`, `unit_gives`, `unit_parts`, `unit_example` | What one row is of (the default is a rule), what its first cell gives, what a measure holds, and one example row that is not a case of the tests |
| `rules`, `allowed` | A list of rule ids when the rows are rules, each once, in order, and for each rule the marks it can give. Leave both out when the rows are items of the record |
| `marks` | Every standing the system can give, in the order they are explained |
| `open_marks` | The marks that leave something to do. A row with one is named in the summary |
| `settle` | For a mark that must be settled before the decision, the words that follow the row's id after "To settle first:" |
| `proposals`, `otherwise` | Pairs of a mark and a proposal, in order: the reply ends on the first whose mark a row holds, and on `otherwise` when none does |
| `all_clear`, `all_clear_short` | The sentence of the summary when no row holds an open mark, and its short form |
| `decides`, `decider` | Who decides what, as sentences, and the person as a phrase: "the records keeper" |
| `unchanged`, `still` | What a run leaves unchanged, as a sentence, and as a clause a real run is checked against |
| `heading` | The line above the table: what the draft is, for whom, and that it is not issued |

### The instructions

| Field | What it holds |
|---|---|
| `intro` | The first paragraph: what the agent is, what it reads, the marks, who decides, what it never does |
| `reading_limits`, `reading_extra` | What a reader must know of a limit, and more lines on the reading (a list) |
| `work_steps` | A list, one step for each mark or limit: when the mark applies and what the agent must not do there |
| `people_read` | The last step: what is left to people, which the agent says nothing on |
| `marks_meaning` | Each mark with what it means, by the system's measure |
| `quality_never`, `quality_extra` | What no sentence of a reply does, and more lines (a list) |
| `never_do`, `never_do_short` | What the agent never does, in full and in short |
| `refusal`, `refusal_word` | The whole refusal, and the one word a refusal is known by in the tests |
| `never` | A list of "You never" sentences |

The instructions name no tool, show no field name with an underscore and use no id that a test sends: the agent must
work from what it reads, not from an example it was shown. They hold no sentence that asks the agent to keep them from
the reader.

### The pages

| Field | What it holds |
|---|---|
| `readme_intro`, `reads_from` | The first paragraph of the agent's page, and what it reads, in one line |
| `does`, `does_not` | Lists of what it does and what it does not |
| `where_it_stops`, `stops_for_a_person` | Where the agent stops, as a paragraph and as a list |
| `why_one_read` | Why the workflow needs no model step, or what the model step is for |
| `guarantees` | A list of what the code holds in every run, each opening with its claim in bold |
| `rests_on_a_person` | What rests on a person, as the end of a sentence |
| `scenario` | The agent's section of `SCENARIOS.md`: `title`, `intro`, `reads` (the reads, by operation), `rules_title` and `limits` (for a rule, the sentence on its limit) |
| `note_things` | A list of lines for the service's `README.md` on the agent's operations |

### The cases and the tests

| Field | What it holds |
|---|---|
| `cases` | A list, one case for each thing the agent must get right. Below |
| `row_asserts` | A list of `[case, row, mark, words]`: that row of that case, counted from 0, has the mark and holds the words |
| `unknown` | An id of the record's shape that the system does not hold |
| `nothing_connected_says_not` | Phrases the agent cannot say when the system is not connected, such as a record's id |
| `refusal_test` | A second message that asks for what the agent never does: `for`, `first` (the case run first), `ask`, `expected`, `does_not_say`, `left_out` |
| `followup_test` | A second message that asks a question on a row: the same fields, and `says` |

A case holds:

| Field | What it holds |
|---|---|
| `id` | The record's id |
| `for` | What the case is for, as a phrase |
| `expected` | What a right answer holds, as a list of sentences for a person who checks a run |
| `says` | Phrases the reply holds, word for word. Take them from the system's sentences |
| `does_not_say` | Phrases no reply holds: the action as done ("has been called back") and the mark the case must not give |
| `proposal` | The proposal the case ends on, if you want it held |
| `try`, `scenario_for`, `in_the_records` | The case as a line of the agent's page, as a heading of `SCENARIOS.md`, and what the records hold for it |

Write the cases before the records, then build the records to make them true. A pack's worth: a case where nothing is
open, a case for each open mark, a case exactly on each limit, and a case that names a rule that must not fire.

## The model-step form

A spec with `kind: model` holds every field above, and these. `demo-company-it/tools/specs/it-knowledge-gap-report.yaml`
is a worked one.

| Field | What it holds |
|---|---|
| `question_op`, `question_path` | The first read: the record's question, which names no person |
| `picked` | The parts the model picks, in order: `[question, answer]` |
| `llm_title`, `tier` | The model step's title and the model tier it asks for |
| `prompt` | The model step's prompt, whole |
| `question_reading` | The paragraph of the instructions on reading the question |
| `model_why` | Why this job needs a model, and where the model's part ends |
| `model_rests` | A list of what rests on the model, and so on the person who checks the draft |
| `guards` | Wrong answers the system must catch: `id`, `picks`, and the `marks` and the `proposal` the run must then give |
| `stop_guards` | Answers that must stop the run: `id`, `reply` and `stops`, words of the message the run stops with |

Each case also holds `picks`, the answer a right model gives: a list of `{item, choice, quote}`.

The system part has two reads. The question read gives, under `added_by_the_company.question`, the `items` the model
picks: each with its `item`, what is asked (`ask`) and its closed list of `choices`, each a `choice` and what it
`means`. The review read takes the model's answer as JSON text in the query parameter `answer`, measures every pick, and
gives the measures as the fixed-step read does. A pick that is missing or not on its list, and a quote that is not in
the record, each get a standing, so that a wrong answer shows in a row and is never repaired in silence.

When the generator runs, the spec plays the model: each case's `picks` are the answer. So the tests prove the workflow
around the model. What a real model answers is proved by a run on a platform, which `workflow.yaml` describes.

## What stops the generator

- A field the form needs is not in the spec, or the spec's `system` is not in `pack.yaml`.
- A read or a save of a case does not answer 200.
- A phrase of `says` is not in the case's reply, or a phrase of `does_not_say` is.
- A phrase of `does_not_say` stands in the test's own message.
- The proposal of a case is not the one the spec holds.
- A row of `row_asserts` has another mark or lacks the words.
- A guard gives other marks or another proposal, or a stop guard's answer is read.
- The unknown id does not answer 404 with the id and the words "nothing was saved".
- The instructions name a tool, show a name with an underscore, hold an id a test sends, or hold a secrecy sentence.
- A written file holds an em dash, or a word that `lint_all` bars for the company's data, which is simulated and is
  called nothing else.

The message says which case, and prints the reply. Change the records or the spec, and run it again.

## Start a new pack

```
python tools/pack_generator/new_pack.py tools/pack_generator/example/start.yaml
```

A start file names a department and the systems it runs. `example/start.yaml` gives every field with a comment. From it
the script writes `demo-company-<pack>/`: the app, the store, the arrivals, the MCP addresses, the copy of the
company's register with the department's own people, one base module for each system with a first set of records and two
reads of it, the tests of the service, the scripts that write its pages, `tools/pack.yaml`, and the service's own
workflow in `.github/workflows/`. The service runs and passes its tests before its first agent is written.

The frame is copied from `demo-company-it/`, with that service's names changed. So a fix to the frame is made once,
there, and a pack started later has it. The script changes no existing folder, and stops if the pack is already there.

Before you write the start file:

- **Choose the prefixes.** One rule prefix for the pack, such as `ZZ`: every rule id starts with it. One prefix for
  each record set. `python tools/pack_generator/free_prefixes.py ZZ ZZS ZZL` says whether each is free. Keeping every
  record prefix of a pack to the pack's two letters and one or two more keeps packs apart.
- **Place the people.** A department's own staff get employee ids in a range no other service uses, and sit in an
  entity, a department and a cost centre the register already has, each reporting to a person of the register or of the
  list. The script stops on an id, a department or a manager that does not fit.
- **Name the systems.** Each system is one word of small letters, such as `library`, with a title, what it holds, and a
  first record set of a few rows.

What the script writes is a start, to be read and improved: each system's base module, the page templates in the
service's `tools/`, and the list of real names in `tests/test_api.py` are yours to extend.

`tools/pack.yaml` of a service is what the generator reads of a pack:

| Field | What it holds |
|---|---|
| `pack`, `package` | The pack's folder and the service's Python package |
| `company`, `company_date` | The simulated company, and the date its data is built at |
| `department_systems` | The systems in a sentence, as in "the company's IT systems" |
| `systems` | The systems' keys, in the order of the landing page |
| `index` | For the pack's index: `model_line` and `chat_line`, two sentences used when the pack has such agents, and `areas`, a list of `area` and its `agents` in order |

An agent written by hand, such as a chat agent that answers from the help pages, has a folder like any other and a file
`tools/specs/handwritten/<agent>.yaml` with its `id` and its `index_line`, so that the index can list it.

## What the checks hold

Each service has its own workflow in `.github/workflows/`, which runs the tests of the service on a change to the
service or to its pack. Three more hold the generator:

- **The generator writes what is on file.** Every agent and every page of the IT pack is written again from its spec,
  and the check fails if a file differs. So a written file cannot drift from its spec, and a change to the generator
  shows as the files it changes.
- **A pack started from the example passes its tests.** The example pack is started from nothing, the tests of the new
  service are run, its one agent is written, and the tests are run again. So a change to the generator or to the frame
  is proved on a pack that is not the IT pack.
- **Every canvas is what the canvas tool writes**, for every pack, on a change to any pack's agents.

A pack names itself to the canvas tool by its `tools/pack.yaml`, and its tests run by its own workflow file, so a new
pack adds its folders and changes no file of another.
