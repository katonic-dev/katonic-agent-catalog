# The agent folder format

Every agent in this catalog has one folder, and every folder has the same files. A person can build the agent from it by hand in Katonic Studio. A script can read it to produce the template the platform's Catalog shows.

```
<pack>/agents/<agent-id>/
  agent.yaml          what the agent is: its form, what starts it, what it needs
  instructions.md     the agent's instructions, word for word
  workflow.yaml       only for a workflow agent: its steps
  workflow/           only where the job is also written as fixed steps with code: see below
  tests.yaml          the tests, each with a known right answer
  sample-data/        invented documents, where a test or the guide needs one (no folder has one yet)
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
  tier: balanced                # the model tier it asks for

# What must be connected before it can do its job.
needs:
  - id: policy-library
    kind: knowledge_source      # knowledge_source | connector | server | api
    required: true
    label: The bank's policies and procedures
    met_by: [SharePoint, Confluence, Google Drive, Notion, File Upload]

# Which systems of the invented bank it reads when you try it. Empty if none.
# In the retail pack the field is demo_retailer_systems, for the invented retailer.
# In the insurance pack it is demo_insurer_systems, for the invented insurer.
# In the telecom pack it is demo_operator_systems, for the invented operator.
demo_bank_systems: []

# What a person decides. Every agent has at least one line here.
stops_for_a_person:
  - It takes no action. A question about a person's own case goes to the right team.

# What it can change, and which of those wait for approval. A draft it saves
# is listed too, with waits_for_approval false. A search sent as a POST is not.
changes: []                     # for example: [{tool: block_card, waits_for_approval: true}]

# Where it stands. Only what has been run counts.
state:
  built_on_a_cluster: false
  tests_passed: false           # every test, five runs in a row
  on_the_catalog_shelf: false
  notes: ""
```

### The kinds of need

| Kind | What it is | Can a Catalog template state it today |
|---|---|---|
| `knowledge_source` | Documents indexed in Knowledge | Yes |
| `connector` | A knowledge connector, such as SharePoint | Yes |
| `server` | An MCP server from the Catalog | Yes |
| `api` | An API you import from its OpenAPI file | Not yet. The build guide says how to connect it by hand |
| `agent` | Another agent of this catalog that a manager agent passes work to | Not as a need. The build guide says how to attach it by hand |

A need of the kind `api` also lists `operations`: the operations the agent's instructions rely on. Any API that offers them will do. The invented bank, the invented retailer, the invented insurer and the invented operator each offer theirs.

## instructions.md

The agent's instructions, exactly as they go into the builder. Rules that hold for every agent here:

- It says what the agent does not do, and what it does when something it needs is not connected.
- It names no tool by its function name. Which tools exist is the platform's to say at run time.
- It carries no placeholder to fill in.
- It never tells the person asking how the agent is built or who connects what.

## workflow.yaml

Only for a workflow agent. The steps in order, what each step reads from the one before, where the approval step sits, and the trigger: by hand, on a clock, by a webhook, or by a call from another system.

The file has one of two forms. A workflow that was built on a cluster and exported is the canvas as the platform wrote it (`type: workflow_dag`, with its nodes and edges). A workflow that wraps a tested chat agent, as every workflow agent of the telecom pack and of the insurance pack does, is written by hand in this plain form:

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

A workflow agent whose `workflow/` folder is written is built once, as those fixed steps, and is not a chat agent with a workflow that wraps it. That is the telecom pack's plan from 30 November 2026. Its `workflow.yaml` keeps the trigger, the form and `checks_on_a_cluster`, and in place of `wraps` and the work step it names the agent, the folder and the message the workflow's Request step receives:

```yaml
name: Trouble Ticket Enrichment          # the agent's name, with no words added
agent: trouble-ticket-enrichment         # the agent folder whose instructions set the reply and whose tests give the cases
built_from: workflow/                    # the steps, the code and the prompt: workflow/README.md
summary: One sentence on what a run does and whose desk the result is for.
trigger: {kind: webhook, also_by_hand: true, event: trouble-ticket, schedule: null}
form:
  - {id: ticket_id, label: Trouble ticket, kind: text, required: true, example: TT-0000}
message: "Prepare the summary of trouble ticket {{ticket_id}}."   # the same plain message the agent's tests send
steps: []                                # only a held change, after its approval step; never a step that hands work to an agent
result: workflow                         # the reply of the folder's last Code step
checks_on_a_cluster:
  - What the tester checks when the workflow is started from Automations.
```

## workflow/

The form a workflow agent is built in since 30 November 2026, in every pack: [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md), in the section "A workflow agent is built once", says why. Before that date it was a second way to give a workflow agent its steps, used where code can do or check part of the job, and the folders written earlier still hold the plain form alone. `workflow.yaml` in its plain form hands the whole job to the tested chat agent in one step. A `workflow/` folder breaks the job up: Tool steps read, a model step gives only the judgement (or there is no model step, where the system already gives every finding), Code steps check the model's answer against what was read and write the reply, and a change that waits for a person sits behind an Approve step. The retail pack has six and the insurance pack has one for each of its 21 workflow agents.

```
workflow/
  README.md               what the form guarantees and what it does not, the steps as a table, the trigger,
                          the full prompt of each model step, how to build it by hand, its state, its limits
  code-step-N-<what>.py.txt   the text of each Code step, to paste into the builder
  step.py                 the same logic as plain Python, standard library only, so that it can be tested
```

A test next to the invented company (`tests/test_workflow_steps*.py`) loads each `step.py`, plays the model's part with right and wrong answers, and holds each code-step text to `step.py`. In the telecom pack the README also lists, under the heading "The tests it answers", every test of `tests.yaml`, as answered or as left out with the reason. The README's State says whether the form has been run on a cluster. A laptop test does not show that.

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

Invented documents, labelled as invented on the first line. Nothing from a real organisation.

## README.md

The build guide, in this order: what it does, what it does not do, what you set up, the build steps, how to try it, where it stops for a person. Every step is one that was run on a cluster. Where an agent is not built yet, or its steps are not written up yet, the guide says so. Anything that does not work yet is said plainly.
