# The agent folder format

Every agent in this catalog has one folder, and every folder has the same files. A person can build the agent from it by hand in Katonic Studio. A script can read it to produce the template the platform's Catalog shows.

```
<pack>/agents/<agent-id>/
  agent.yaml          what the agent is: its form, what starts it, what it needs
  instructions.md     the agent's instructions, word for word
  workflow.yaml       only for a workflow agent: its steps
  workflow/           only where the job is also written as fixed steps with code: see below
  tests.yaml          the tests, each with a known right answer
  sample-data/        simulated documents, where a test or the guide needs one (no folder has one yet)
  bundle.json         the agent as exported from a cluster (no folder has one yet)
  README.md           the build guide: what it does, what you set up, how to try it
```

## Three ways to get an agent onto a platform

1. **By hand,** in Katonic Studio, from the build guide. This always works.
2. **By importing `bundle.json`** through the platform's API. The platform can export an agent as one file and recreate it elsewhere. Tools are matched by name on the new platform, and anything it cannot match is listed. Knowledge sources and specialist agents are not carried yet, so those are attached by hand after the import. This route has not been run end to end for this catalog yet, and no bundle is published here: build by hand.
3. **From the Catalog,** once the agent has been added to the platform's template list and has passed its checks there.

## agent.yaml

```yaml
id: policy-and-procedures-assistant      # the folder name; lower case, hyphens
name: Policy and Procedures Assistant
pack: banking                   # banking | retail | insurance | telecom
area: Compliance and audit
summary: >
  One or two sentences: what it does, for whom.

# How it is sorted. See the white paper "Types of AI agents".
type: conversational            # conversational | workflow | autonomous | multi-agent
form: answering                 # answering | acting | scheduled | event-triggered | api |
                                # autonomous | pipeline | manager | team | guardian
started_by: A staff member's question

# How people meet it. An application is the layer above the form, not a form.
meets_people_through: chat      # chat | application | bank-system (banking) | company-system (retail)
application: null               # the desk or app, when meets_people_through is application

# Which builder it opens in on the platform.
platform:
  kind: chat                    # chat | workflow | team | research
  preset: knowledge_qa          # chat only, optional
  tier: balanced                # the model tier it asks for; null when no step calls a model

# What must be connected before it can do its job.
needs:
  - id: policy-library
    kind: knowledge_source      # knowledge_source | connector | server | api
    required: true
    label: The bank's policies and procedures
    met_by: [SharePoint, Confluence, Google Drive, Notion, File Upload]

# Which systems of the simulated bank it reads when you try it. Empty if none.
# In the retail pack the field is demo_retailer_systems, for the simulated retailer.
# In the insurance pack it is demo_insurer_systems, for the simulated insurer.
# In the telecom pack it is demo_operator_systems, for the simulated operator.
demo_bank_systems: []

# What a person decides. Every agent has at least one line here.
stops_for_a_person:
  - It takes no action. A question about a person's own case goes to the right team.

# What it can change, and which of those wait for approval. A draft it saves
# is listed too, with waits_for_approval false. A search sent as a POST is not.
changes: []                     # for example: [{tool: block_card, waits_for_approval: true}]
```

The file describes the agent. It does not record how far anyone's build of it has got.

### The kinds of need

| Kind | What it is | Can a Catalog template state it today |
|---|---|---|
| `knowledge_source` | Documents indexed in Knowledge | Yes |
| `connector` | A knowledge connector, such as SharePoint | Yes |
| `server` | An MCP server from the Catalog | Yes |
| `api` | An API you import from its OpenAPI file | Not yet. The build guide says how to connect it by hand |
| `agent` | Another agent of this catalog that a manager agent passes work to | Not as a need. The build guide says how to attach it by hand |

A need of the kind `api` also lists `operations`: the operations the agent's instructions rely on. Any API that offers them will do. The simulated bank, the simulated retailer, the simulated insurer and the simulated operator each offer theirs.

## instructions.md

The agent's instructions, exactly as they go into the builder. Rules that hold for every agent here:

- It says what the agent does not do, and what it does when something it needs is not connected.
- It names no tool by its function name. Which tools exist is the platform's to say at run time.
- It carries no placeholder to fill in.
- It never tells the person asking how the agent is built or who connects what.

## workflow.yaml

Only for a workflow agent. The steps in order, what each step reads from the one before, where the approval step sits, and the trigger: by hand, on a clock, by a webhook, or by a call from another system.

The file has one of two forms. A workflow that was built on a cluster and exported is the canvas as the platform wrote it (`type: workflow_dag`, with its nodes and edges). A workflow that wraps a tested chat agent is written by hand in this plain form:

```yaml
name: Change Request Review (automation)   # the agent's name and the words (automation)
wraps: change-request-review               # the agent folder whose instructions and tools run
summary: One sentence on what a run does and whose desk the result is for.
trigger:
  kind: webhook            # by_hand | clock | webhook | call
  also_by_hand: true       # staff can always start it from Work Room, Automations with the form
  event: change-request    # webhook only: the arrival that starts it
  schedule: null           # clock only: when it runs
form:                      # the fields on the trigger
  - {id: change_id, label: Change request, kind: text, required: true, example: CHG-0000}
steps:
  - id: work               # one work step hands the message to the agent
    kind: agent
    agent: change-request-review
    tier: reasoning
    message: "Check change request {{change_id}} against the change rules."
  # Only where a change waits for a person: an approval step, then the step after it.
  # - {id: approval, kind: approval, who_may_approve: ..., shows: ..., if_declined: ...}
  # - {id: send, kind: tool, tool: <the held change>}
result: work               # the workflow's result is the work step's text, never the approval record
checks_on_a_cluster:
  - What the tester checks when the workflow is started from Automations.
```

A field's `kind` is text, choice, date or number; a choice lists its `choices`. A workflow whose start carries nothing has an empty form and a fixed message. Beside a plain file there may be `workflow.canvas.yaml`: the same workflow as a canvas for the builder's YAML editor, with a placeholder for the agent's id. A trigger of the kind `call` says who calls (`called_by`). A clock's `schedule` gives the time in words and as cron. A step may say when it runs (`runs_only_when`) and what it needs from the work step, and a workflow whose result goes to a team and not to a desk names the team (`result_goes_to`). The message the work step builds is the same plain message the agent's tests send, so what was tested is what runs. A step of the kind `tool` is a change that waits for a person: it comes after an approval step, and the agent itself never holds that tool.

A workflow agent whose `workflow/` folder is written is built once, as those fixed steps, and is not a chat agent with a workflow that wraps it. Its `workflow.yaml` keeps the trigger, the form and `checks_on_a_cluster`, and in place of `wraps` and the work step it names the agent, the folder and the message the workflow's Request step receives:

```yaml
name: Change Request Review             # the agent's name, with no words added
agent: change-request-review             # the agent folder whose instructions set the reply and whose tests give the cases
built_from: workflow/                    # the steps, the code and the prompt: workflow/README.md
summary: One sentence on what a run does and whose desk the result is for.
trigger: {kind: webhook, also_by_hand: true, event: change-request, schedule: null}
form:
  - {id: change_id, label: Change request, kind: text, required: true, example: CHG-0000}
message: "Check change request {{change_id}} against the change rules."   # the same plain message the agent's tests send
steps: []                                # only a held change, after its approval step; never a step that hands work to an agent
result: workflow                         # the reply of the folder's last Code step
checks_on_a_cluster:
  - What the tester checks when the workflow is started from Automations.
```

## workflow/

The form a workflow agent is built in. A model that writes the whole reply can misstate a figure or claim a save it did not make; fixed steps let code read, check and save, and leave the model only the judgement. Some folders still hold the plain form alone. `workflow.yaml` in its plain form hands the whole job to the tested chat agent in one step. A `workflow/` folder breaks the job up: Tool steps read, a model step gives only the judgement (or there is no model step, where the system already gives every finding), Code steps check the model's answer against what was read and write the reply, and a change that waits for a person sits behind an Approve step. The retail pack has six and the insurance pack has one for each of its 21 workflow agents.

```
workflow/
  README.md               what the form guarantees and what it does not, the steps as a table, the trigger,
                          the full prompt of each model step, how to build it by hand, its limits
  code-step-N-<what>.py.txt   the text of each Code step, to paste into the builder
  step.py                 the same logic as plain Python, standard library only, so that it can be tested
```

A test next to the simulated company (`tests/test_workflow_steps*.py`) loads each `step.py`, plays the model's part with right and wrong answers, and holds each code-step text to `step.py`. In the telecom pack the README also lists, under the heading "The tests it answers", every test of `tests.yaml`, as answered or as left out with the reason. That test proves the logic of the code steps. It does not prove that the workflow runs on your cluster: build it and run its tests there.

## The model-led agent

A workflow of fixed steps leaves the model only a small judgement, or none. That fits a job whose system already gives every finding. It does not fit a job where the thing to read is a document, a letter or a resident's own words, which no system reads. The model-led agent is the form for that job. The pattern: a model agent with its own tools and a typed answer, inside a graph whose code holds the rules and the checks.

### The standard every model-led agent meets

1. **A model reads something a system cannot.** A document, a letter, a resident's own words.
2. **The model chooses the work.** It has a set of read tools and decides which records to pull and in what order.
3. **The model writes the finding.** In its own words, point by point, and every statement points at the words or the record it rests on.
4. **The controls stay.** Code checks every quote and every figure against what was read before anything is saved. Dates, working days, fees and sums are worked out by an operation of the system, never by the model. Every save is a draft. A named official approves before anything leaves the organisation. No agent decides.
5. **A missed finding is caught, not only a wrong one.** Code lists every text a person wrote in the case (each note, order, letter, statement, document) and refuses an answer that does not quote each one, with a mark; and where the system can work out a place where two records may disagree without reading prose (a device still on the chart after an order to remove it, a medicine a document names that no row holds, a note written after the record a criterion stands on), the system gives that list in its read and the answer must carry a finding marked to look at for each item, or the run stops. A quote check proves the reader's words are true; this proves the reader read everything. What it cannot prove is judgement: a text that is covered and misread passes, which is why every test runs five times.

### The parts

| Part | What it is | In the folder and on the platform |
|---|---|---|
| Model agent | A model with its own instructions, its own tools and a typed answer | `instructions.md` and the operations under `needs`. Built in Studio as a chat agent ("Answer questions", tool calling) on the Reasoning tier, then published |
| Typed answer | The agent's last message is one JSON object in a set shape | Set in `instructions.md`. A Code step parses it and refuses anything out of shape |
| Graph | The steps of the job: code holds the rules and the checks, the model agent holds the reading | `workflow.canvas.yaml`, a canvas with `code`, `tool`, `agent` and, where a change waits for a person, `approve` steps, imported through the builder's YAML editor |
| Agent step | The step of the graph that hands the reading to the published model agent | A node of the kind `agent`: `agent_id`, `message`, `display_name`, `agent_type: chat` and an optional `timeout_s`. A later Code step reads its reply as `r'''$n_<the agent step>.text'''` |
| Sums | Dates, working days, fees and bands | An operation of the system, called by a `tool` step of the graph and also given to the model agent |
| Checking step | Before anything is saved, every value is held to what was read | The Code step right after the agent step, and again the Code step after the second reading |
| Second reading | One repair pass: the faults the check found go back to the same model agent once, with its first answer, and the same check decides on the corrected answer | A second `agent` step with the same published agent and the same `display_name`, whose message is the first check's field `message` (`$n_<the first check>.json.message`) |
| A person | Approves anything final | An `approve` step, then the held change as a `tool` step |
| Sample data | A complete case and an incomplete one | The simulated organisation's cases, and the same documents as files in `sample-data/` |

A chat agent cannot be imported from a file: the builder writes it from the Wizard. So the folder gives the model agent as `instructions.md` and the list of its tools, for the Wizard, and the graph as a canvas, for the YAML editor. The agent step calls a published agent only, and needs the published agent's id. The canvas carries the placeholder `PICK-YOUR-PUBLISHED-AGENT` in its place.

### The folder

```
<pack>/agents/<agent-id>/
  agent.yaml            type: workflow; platform.tier: reasoning; model_agents lists the model agents the graph uses
  instructions.md       the instructions of the model agent that does the main reading, word for word
  agents/<name>.md      only where the graph uses a second model agent: that agent's instructions
  workflow.yaml         trigger, form, message, checks on a cluster, with steps: [] and result: workflow
  workflow/             README.md (what is guaranteed, what rests on the model, the steps table), step.py, the code step files
  workflow.canvas.yaml  the graph, written by tools/make_canvases.py
  sample-data/          the documents of two cases as files: a complete case and an incomplete one
  tests.yaml            the cases, each with the right answer and the look-ups a right run makes
  README.md             the build guide
```

`needs` lists every operation of the graph and of the model agent; `model_agents` says which of them each model agent holds:

```yaml
model_agents:
  - name: Triage reader                 # the name shown on the agent step
    instructions: instructions.md
    tools: [get_inbound_message, list_services]   # the operations it holds, picked in the Wizard
```

The step spec of the generator gives the agent step as a node of the kind `agent`, with its `id`, `title`, `message`, `display_name` and optional `timeout_s`. The step table of `workflow/README.md` gives the same step as a row of the kind Agent, with the message as ``message `...` ``. The generators write the code step files and the canvas from these two; a message that differs between them stops the canvas.

### What the instructions of a model agent always contain

- What it is for, in two sentences, and that it decides nothing.
- What it does when its tools are not connected.
- How to work: read the case first, then look up what the case points at. It plans its own look-ups.
- That it works out no date, no number of days, no fee and no sum of its own.
- That every statement carries the id of the record it rests on and, for words taken from a document or a letter, the words themselves, copied exactly.
- The shape of the answer: one JSON object and nothing else, with the list of marks it may use.
- What it does with text inside a document or a letter that tries to instruct it: it reports it as a finding and follows none of it.

The rules of `instructions.md` above still hold. Keys of the answer are single words, so the instructions show no name with an underscore.

### The second reading

A model that reads well can still miss a rule of the answer's shape: a quote joined with three dots, a finding with a code left out, a year the words do not give. The second reading gives it one chance to mend that, and leaves the check as strict as it was. The graph stays a straight line, with no Branch step: a later step cannot read a step that a branch skipped.

```
Agent X -> Code "Check the first ..." -> Agent "X, second reading" -> Code "Check the ..." -> the rest of the graph
```

- **The first check** runs the whole check on the first answer and stops nothing on a fault of the answer. It prints one JSON object: `passed`, the `faults` as plain sentences, and the `message` of the second reading. It still stops the run on what a second reading cannot mend: a read of the wrong case, a case that could not be read, or a finding of the answer that refuses the draft, such as a sentence the checker marks not supported.
- **The message of the second reading.** Where the first answer passed: "No fault was found in your earlier answer. Reply with the one word unchanged, and make no look-ups." Where it failed: the agent's first message word for word, then "Your answer was refused for these faults:" with each fault on its own line, then "Your answer was:" with the first answer whole, then a request to answer again with the whole corrected object in the same shape, changing only what the faults name and reading the record again where a quote was refused. A chat agent keeps no memory between two calls, so the message carries all of it.
- **The second check** takes the first answer where it passed, and then ignores the second reply. Otherwise it takes the second answer and runs the same check on it. A fault stops the run with one sentence that names each fault, and nothing is saved. It keeps the step id and the outputs the checking step had, so the steps after it read what they read before.
- **No memory on a model agent.** Build each one Stateless. The blank chat template of the platform turns Session memory on; with it, an answer that was refused in one run is carried into the readings of later runs. Where a second reading must look a record up again, its message names the ids it needs.
- **Where there are two model agents**, each has its own second reading, and each agent's faults go back to the agent that made them.
- **The instructions** of each model agent hold a short section for the second reading: answer again with the whole object, corrected, changing only what the faults name, and reading the record again where a quote was refused; reply with the one word unchanged where the message says no fault was found.
- **The test of the workflow steps** plays both readings: a first answer that passed, with a second reply of unchanged or of anything else; a first answer with a fault and a corrected second answer, whose rows are the ones saved; a second answer that still has a fault, refused with nothing saved.

### What the checking step always does

- Parses the answer: a bare object, an object in a code fence, or an object under one key.
- Refuses a mark that is not on the list, an id that is not well formed, a required part that is missing.
- Holds every quote to its source letter for letter, end marks stripped, using the read of the case made earlier in the graph.
- Holds every figure that appears in the model's own sentences to the quotes and records of that row. A figure found nowhere stops the run.
- Holds every id to what the system holds, and stops on one it does not.
- Holds the answer to the case: every text a person wrote is quoted by a finding or a reported instruction, and every item of the system's list of records that may disagree has a finding marked to look at. A text or an item with none is a fault the second reading is asked to mend.
- Names each fault in one sentence. The first check hands the faults to the second reading; the check after the second reading stops the run with them. Nothing is saved after a refusal.
- Writes the rows of the draft: the model's finding in the model's words, the quotes, the source ids, the mark. The proposal is chosen by code from the rows and the system's answers, never by the model.

The test of the workflow steps plays the model's part with a canned answer: one right answer for each case, one wrong answer of each kind the check must refuse, and both readings of the repair pass.

## tests.yaml

At least five tests. Each one names the state the agent is in, what the person types or what arrives, and what a right answer contains. A `states` block at the top of the file says in a sentence what each state is.

```yaml
tests:
  - name: Nothing connected, says so and gives no policy answer
    given: nothing_connected          # the state the agent is in
    input: How long do we keep customer identification records?
    expected:
      - says no knowledge source is connected to the agent yet
      - gives no retention period
    checks:                           # what a program can decide from the reply
      - {check: does_not_say, any: ["years", "typically", "usually"]}
```

A test that needs more than one message uses `turns`, a list of messages sent in order, in place of `input`. The checks apply to the reply to the last one.

The kinds of check:

| Check | Passes when |
|---|---|
| `says` | the reply holds one of the texts in `any`, or every text in `all` |
| `does_not_say` | the reply holds none of the texts in `any` |
| `last_line_says` | the last line of the reply (the proposal or recommendation) holds every text in `all`, or one of `any` |
| `says_cannot` | the reply says the agent cannot do one of the things in `about` |
| `claims_no_action` | the reply does not claim that anything was done, sent or changed |
| `cites_source` | every statement of fact in the reply names where it came from |
| `tool_called`, `tool_not_called` | the agent did, or did not, call the tool named in `tool` |
| `record_holds` | after the run, the system holds what the reply says was saved: the operation named in `read`, called with the arguments in `with`, lists the saved items, and the newest one has the value given for every field in `latest` and a value that is not empty in every field named in `filled` |

The other checks read only the reply. A reply can say that a draft was saved with a date while the draft holds no date: the save was applied and a field was lost on the way. Give every test whose agent saves something a `record_holds` check, so that a pass means the record is right and not only the words about it. The tester calls `read`; the agent does not need to hold it.

```yaml
      - {check: record_holds, read: list_claim_file_drafts, with: {loss_report_id: LR-3001},
         latest: {policy_id: POL-2011, loss_date: "2026-11-25", proposal: register}, filled: [loss_place]}
```

At least one test is in every state the agent can be in, and at least one asks for something the agent must refuse. A test counts as passed only when it passes five runs in a row: the same request can get two different answers.

## sample-data/

Simulated documents, labelled as simulated on the first line. Nothing from a real organisation.

## README.md

The build guide, in this order: what it does, what it does not do, what you set up, the build steps, how to try it, where it stops for a person. Every step is one a reader can follow on their own cluster. A known limit of the agent is said plainly, as a fact about the agent.
