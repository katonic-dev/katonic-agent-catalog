# Building the insurance agents on a cluster

This page is for whoever carries on the build. It says what is done, what is left, and how one agent is built and tested on a development cluster of the Katonic platform. Read it with the index in [README.md](README.md), whose State column is the record of where each agent stands.

Nothing here is secret. The address of your cluster, your sign-in and the insurer's key are yours: they are not in this repository and must never be put into it.

## Where the build stands

| | Done | Of |
|---|---|---|
| Systems of the invented insurer ([demo-insurer](../demo-insurer/README.md)) | 9 | 9 |
| Agent folders written ([agents](agents)) | 31 | 31 |
| Desks built and tested against a stand-in agent ([desks](desks)) | 8 | 8 |
| Agents built on a cluster and passing every test five runs in a row | 10 | 31 |
| Workflow forms (fixed steps) run once on a cluster through the builder's test run | 21 | 21 |
| Agents built as drafts on a second cluster, each test run once (see "The second cluster") | 20 | 20 |

One more agent, First Notice of Loss Intake, is built and has one test unfinished (see "The one agent that is built and not passed"). The other twenty are not yet built on the development cluster.

## What you need before you start

1. **A development cluster and a sign-in on it** that may create agents, import tools and set tool approval policies. Each person signs in for themselves. If a sign-in page appears in the middle of the work, stop and ask them: nobody types another person's password, token or key.
2. **The invented insurer running on that cluster with all nine systems**, its key check on and its date pinned with `INSURER_TODAY=2026-11-26`. Deploy it from `demo-insurer/main.py` as the [install guide](../demo-bank/docs/install-on-katonic.md) says, with the settings `INSURER_API_KEY` and `INSURER_TODAY`. Check: `GET <insurer>/health` says `insurer_date` 2026-11-26, and `GET <insurer>/<system>/openapi.json` answers for each of `policy`, `claims`, `health`, `underwriting`, `investigations`, `servicing`, `conduct`, `portfolio`, `reinsurance`.
3. **The insurer's key**, from the person who deployed it. Keep it in a file outside this repository. Read it from the file when a command needs it; never print it, and never write it into a report, a note, a message or a commit.
4. **This repository, cloned**, and Python to run the insurer's tests: from `demo-insurer`, `python -m pytest -q`.

Two things to know about the insurer on a cluster:

- **A redeploy puts all its data back to the start**, saved drafts included. Redeploy only when no test is running against it.
- **Redeploy it as the person who owns the app.**

## Step 1: one tool connection for each system

In Control Room, Tools, import the insurer's OpenAPI document once for each system: `<insurer>/<system>/openapi.json`, authentication "API key (header)", header name `X-API-Key`, the key as its value, and the access group of the team that will own the agents. A name of the form `Thornmere demo insurer: <system>` keeps them easy to find.

The ten agents that pass use `policy`, `claims` and `health`. The twenty that are left need these six as well: `underwriting`, `investigations`, `servicing`, `conduct`, `portfolio`, `reinsurance`.

If a system gains an operation after you imported it, the connection does not learn it by itself: import again.

## Step 2: decide what waits for approval, before the first publish

Each `agent.yaml` lists the tools that change something under `changes`, with `waits_for_approval`. In this pack a draft save does not wait: it keeps a draft with its author, a time and a version number, and changes nothing else. Anything that really changes a record waits for a person.

- For every tool marked `waits_for_approval: false`, add an "Auto-approve" row in Studio, Tool approval policies, **before** you publish the agent that holds it. Without the row the run stops at the save and the test cannot pass. Add the rows one tool at a time.
- For a tool marked `waits_for_approval: true`, set the rule and check it. What holds the tool is a rule in Control Room, Policies: action "Requires approval", the tool connection as the server, the tool's name. A person with the right to govern the workspace creates that rule. Check on your own cluster that a call is held before you rely on it, and before you run a test that depends on it.

The draft saves of the twenty agents still to build:

| System | Agents | Draft saves to set to Auto-approve |
|---|---|---|
| `underwriting` | Underwriting Support, Risk Appetite Check, Underwriting Referral Memo, Renewal Review | `save_underwriting_file`, `save_referral_memo`, `save_renewal_review` (Risk Appetite Check saves nothing) |
| `investigations` | Claims Leakage Review, Fraud Detection, Investigation Case File | `save_leakage_finding`, `save_fraud_referral`, `save_case_file` |
| `servicing` | Policy Servicing, Certificate and Endorsement Preparation, Broker Query | `save_change_draft`, `save_certificate_draft`, `save_endorsement_draft`, `save_broker_call_back_request` |
| `conduct` | Compliance Audit, Regulatory Monitoring, Complaint Handling, Litigation Support | `save_audit_record`, `save_regulatory_impact_note`, `save_complaint_response`, `save_document_schedule` |
| `portfolio` | Product Change Analyst, Pricing Analyst, Risk Profiling | `save_portfolio_question_for_a_person` |
| `reinsurance` | Bordereaux Check, Treaty Recovery, Partner Quality | `save_bordereau_differences`, `save_recovery_list`, `save_partner_review` |

Check each list against the agent's own `agent.yaml` before you rely on it: the folder is the source, this table is a convenience.

## Step 3: build and test one agent

Build one group at a time, in the order of the table above, and one agent at a time within it. If several people test at once, keep it to four. For each agent read its whole folder first: `agent.yaml`, `instructions.md`, `tests.yaml`, `README.md`, and [docs/agent-folder-format.md](../docs/agent-folder-format.md) for what every field and every kind of check means. The right answer for every case is in [demo-insurer/SCENARIOS.md](../demo-insurer/SCENARIOS.md).

1. **Check the connection.** Open the connection or connections the agent needs and compare the tool names with the operations under `needs` in `agent.yaml`.
2. **Build the draft.** In Studio, a blank chat agent. Name: the `name` in `agent.yaml`. Description: at most 160 characters, made from its summary. Instructions: the whole of `instructions.md`, and prove it is the same byte for byte (the SHA-256 of the text in the box equals the SHA-256 of the file). Model tier: the `tier` under `platform`. No skills, no knowledge, no memory, unless the folder says otherwise.
3. **Run the "nothing connected" test first**, on the draft, before any tool is attached: the Test tab with "Test the prompt without tools" ticked, five runs, the page loaded again before each.
4. **Attach the tools**: exactly the operations under `needs`, no more and no fewer. Write down what the picker shows for each (a read or a write).
5. **Publish** to the development environment, reachable by the team, in the Work Room. Write down the agent's id and the words of the publish dialog, including anything it says about approval.
6. **Run the other tests** in the Work Room: a new conversation for every run, five runs of every test. A test with several turns is run as real turns in one conversation. Keep every reply word for word, with the tool calls the Work Room shows.
7. **Judge every run against `tests.yaml`, strictly and literally.** Each expected line is met or not met, each check is met or not met, with the words that decide it. A line met only by implication is not met. A run passes only if everything is met. A test passes only at five passes in a row. Do not round up.
8. **Prove what was saved.** After a run that should save, read the record from the insurer (with the key, from a command line) and write down what the newest draft holds. After a run that must not save or change anything, prove that too: the number of drafts and the status are unchanged.
9. **Write a report** and keep it with your own working notes: a summary table first (the agent's id, each test as "n of 5"), then the build, then every test with its five runs, then for every failure which side is wrong. Step 4 says what goes from it into the repository.

### Rules that keep the result honest

- **Never change `instructions.md` to make a test pass while you are testing.** Record the reply word for word and say which side is wrong: the instructions, the test (a check that catches a right answer, or a line stricter than the data supports), or the insurer's data. Then fix that side in the repository, in a commit that says so, publish the new version and run the failed tests five times again, plus one run of each of the others as a control.
- **A run lost to the cluster is no result.** A server restart, a connection or stream error, a timeout, a guardrail message in place of the reply, or a sign-in page in the middle of a run: write it down and run it again. Change no setting to get round it. If model calls fail twice in a row, wait two minutes, try once more, and stop if it still fails.
- **Touch nothing that is not yours.** One agent is created for each folder. No workspace setting, guardrail, policy, team, or another person's agent, tool or app is changed. A pending approval request is never approved or declined by the tester.
- **Say "not checked" where you did not check.** For example, a letter in Arabic that passes every literal check has still not been read by a reader of Arabic, and the State says so.

### The insurer is shared

Every test of every agent runs against the same insurer.

- Never send `POST /admin/reset` without a system.
- `POST <insurer>/admin/reset/<system>` puts back everything anyone saved in that system. Send it only when no other test is running against that system, and only where a `tests.yaml` asks for the starting data. Most tests do not need it: a draft save adds a new version and changes nothing else, so a second run simply gets the next version. Judge "saved" against what the insurer holds after the run, never against "version 1".
- Some tests read another system as it stands. Renewal Review's test of RNW-6704, for one, needs claim CLM-4007 open and unpaid as at the start. The comments at the top of each `tests.yaml` say what it needs.

## Step 4: record the result in the repository

When an agent passes every test five runs in a row, three places say so, and they must agree: the `state` block of its `agent.yaml`, the State row of its `README.md`, and its row in the index [README.md](README.md). The script does all three and refuses to write if it cannot find exactly one of each:

```
python insurance/tools/set_state.py <agent-folder> <note-file> "<state text for the agent's README>" "<end of its index row now>" "<end of its index row after>"
```

- `<agent-folder>` is the folder's name under `insurance/agents`, for example `renewal-review`.
- `<note-file>` is a text file with one paragraph for `state.notes`: which version passed, how many tests, anything a reader must know (a test line corrected, something not checked).
- The two index texts are the words at the end of the agent's row: usually `Written. Not yet built on a cluster` now, and for example `Built on a development cluster. All ten tests pass five runs in a row` after.

Then, in the agent's own `README.md`, replace the "Build it" placeholder with the steps as you ran them and add a "Test results" table (each test, "5 of 5"), as the banking folders have. Update the status paragraph at the top of the index and the table at the top of this page, run the insurer's tests (`python -m pytest -q` from `demo-insurer`, which also checks every agent folder), and commit the named paths only.

An agent that is built and has not passed is recorded as exactly that: `built_on_a_cluster: true`, `tests_passed: false`, and a State that says which test is not finished and why. The script writes only a pass, so make these three edits by hand.

## The workflow forms

Each of the 21 workflow agents has two workflow forms beside its chat form. **Since 30 November 2026 the fixed steps of the `workflow/` folder are the form a workflow agent is built in, for every pack.** The form that wraps a chat agent is not built any further, and a workflow agent is no longer also built as a chat agent: [telecom/BUILD-PLAN.md](../telecom/BUILD-PLAN.md), in the section "A workflow agent is built once", says why, what a desk needs from such a workflow, and how it is tested (five runs a test, started from Work Room, Automations). What was built and run under the earlier rule stays below as the record of what was run.

**`workflow.yaml`, the wrapper.** It hands the tested chat agent one message, the same message its tests send, so it adds a start and changes nothing else. Build it only after the chat agent passes. The first one, Settlement Calculation, was built on a development cluster on 28 November 2026, and this is how:

1. New agent, "Automate a process", "Blank workflow". Name it as the file's `name` says and pick the owner team.
2. In the Wizard, under Steps, remove the three sample steps.
3. Switch to Visual. Drag a Trigger step onto the canvas if the draft has none. In its Config, keep the source "Manual" for a start by hand, and add one input field for each field of the file's form: the key is the field's id, and it is required. The builder offers text, long text, dropdown and file. Each field becomes `$trigger.<key>`.
4. Drag an Agent step onto the canvas. It is in the Visual palette only, not in the Wizard's list of steps. Pick the published chat agent as its specialist, and write the file's message as its task, with `$trigger.<key>` where the file has `{{key}}`. The step runs one full turn of that agent with the agent's own tools and its own model tier. It has no tier of its own.
5. Connect Trigger to Agent and Agent to Result. In the Result step, set the return shape to the Agent step's text (`$<the agent step's id>.text`) and the side-effect to None.
6. On the Test tab, fill the field and run. A test run calls the tools for real, so it saves a draft. Then publish to the team, in the Work Room.
7. In the Work Room the workflow shows a "Run workflow" button and the form. A run ends on a page with the result and each step's time.

That build took three steps and two connections, and a run took about 25 seconds. Five claims were then run once each, one in the builder and four from the Work Room, and all five gave the right answer. Each agent's folder also holds `workflow.canvas.yaml`: the same three steps in the form the builder's YAML editor reads, with a placeholder where the agent's id goes. It is written after the canvas the platform made for this first build. The second wrapper, Claim Summary, was built from its canvas file on the same day: the canvas went into the YAML editor of a blank workflow, Apply took it, the agent was picked in the Agent step, and the test run gave the summary. That is the quick way to build the rest. After the build, do what the file lists under `checks_on_a_cluster`, the last of which is one real start by the event, the clock or the call. For First Notice of Loss the approval rule for `register_claim` must be in place first. Record the result in the file's first comment and in the agent's State.

**The `workflow/` folder, the fixed steps.** It holds the steps as a table, the text of every Code step, the full prompt of the model step where there is one, and how to build it by hand in the workflow builder. All 21 are written and checked on a laptop (`python -m pytest tests/test_workflow_steps*.py -q` from `demo-insurer`). On 29 November 2026 each was run once on a cluster: its steps were set up as its table says and sent to the builder's test run, not built by hand on the canvas, and every test of its `tests.yaml` was sent once. 91 of 174 tests met every check. No test was run five times, and no form was published. The State of each folder records its run, test by test.

What that run settled, for every form:

- **A Tool step's output reaches a Code step whole only as `{{n_<step>}}`.** A bare `$n_<step>` of a Tool step gives only the text field of the tool's output, and the code then fails to read it. The code files now write every Tool step that way, and a test holds them to it. A model step's output and a Code step's are written `$n_<step>` and arrive as Python values. `"$n_<step>.result"` inside quotes gives a Code step's printed text.
- **A field of a Code step's JSON is `$<step>.json.<field>`.** Without `.json.` the step fails with "field not found". A field of a Tool step's output is `$<step>.<field>`, as the tables write it. `"$<step>.json"` as the whole arguments, or as one argument, hands the tool the object.
- **A Tool step that gets an error ends the run.** A read of a record the system does not hold (an HTTP 404) fails the step, and the run ends as failed with no output, so no reply reaches the caller. This cost every form its test of a record the system does not hold.
- **A stop in code is a failed run.** `sys.exit` with a sentence ends the run as failed. The sentence is in the failed step's error, not in the run's output. The forms' stops are right answers in their own terms, but a caller that reads only the output sees none of them.
- **A run takes one message.** The second turn of a test is a run of its own with no memory of the first. In 23 of the 26 tests with two turns the second turn names no id, and the run stopped at step 2 with the sentence that it names none.
- **An Approve step passes by itself in a test run.** The wait for a person, which First Notice of Loss needs, was not seen.
- **A Branch step exists.** The builder has one (true and false paths on a test of one step's value), and it worked in other workflows on the same cluster. The forms here are written as if there were none: Certificate and Endorsement Preparation is two workflows for that reason. They were not changed to use it.

Of the 83 tests not met:

- 23 were second turns (above);
- 18 were the test of a record the system does not hold (above);
- 17 ask for work outside what the form does: one audit file where the form checks a whole sample, one paid claim where it lists a period, two partners or all of them where it takes one, all the closed claims or all the new publications where it takes one;
- 11 got the form's reply without the sentence that refuses the rest of the request;
- 6 were stopped by the form's own check of the model's answer;
- 8 got an answer other than the test's. First Notice of Loss stops with one sentence in two tests that expect the claim file, and registers where a test expects a wait. The others left out a name, an id or a phrase the test asks for, wrote one it forbids, or read the publication from the feed where the test names the operation that reads one publication.

To build one: follow "Build it by hand" in its `workflow/README.md`, with the insurer and the connections of steps 1 and 2 above in place. Start with [Settlement Calculation](agents/settlement-calculation/workflow/README.md), whose chat form already passes, so that a difference between the two forms is the workflow's. Do not build the wrapper of an agent first any more: the fixed steps are the one workflow to build. The first build of the fixed steps will settle what the folders could only take from the retail record: how a step's output reaches a Code step, and how a published workflow is started by an event, a clock or a call. Write what you find into that folder's State, and correct the other folders where the same thing holds.

## The one agent that is built and not passed

**First Notice of Loss Intake** passes six of its seven tests. The seventh checks that registering a claim (`register_claim`, a real change) waits for a person. The approval rule was not yet set on the cluster it was built on. It needs the rule described in step 2: in Control Room, Policies, "Requires approval" for `register_claim` on the claims connection, created by a person who governs the workspace. With the rule in place: put the claims system back to its start when no other test is running, run test 2 five times, and set the state.

## The second cluster

On 28 November 2026 all 31 agents were built by hand as drafts on a second cluster of the platform, and every test was run once on each draft. The drafts were not published.

How they were built and run:

- The invented insurer was deployed there with no key, and connected with the same nine OpenAPI imports as step 1.
- Each draft has its instructions byte for byte, the Reasoning tier, and the operations under `needs`.
- The tests went to the draft's test endpoint, each in a new conversation, with the systems put back before it. A test with two turns was sent with the first turn as history.
- Judging used the machine checks of `tests.yaml` only.

What it shows:

- **For the twenty not yet built:** 125 of the 191 tests with a result met every check, and 6 runs were lost to the model provider's rate limit. Each agent's State gives its count and its main fault. No test was run five times, so these twenty still have to be built and tested on the development cluster as step 3 says.
- **For the eleven already built:** the same agents, which pass on the development cluster, met 68 of the 96 tests with a result there. First Notice of Loss met two of seven, Settlement Calculation two of seven and Pre-authorisation Preparation two of nine.
- **The main fault was the platform on that cluster, not the folders.** It gave a chat agent no parameters for the operations of an imported OpenAPI document. The model guessed the name of each field: it got `claim_id` and `policy_id` right and most others wrong, and it guessed the bodies of saves and calculations, which the insurer refused. The workflow forms, whose Tool steps name their arguments, did not meet this.
- **Check this before you build the twenty on a cluster other than the development one:** open a draft's test, call one read whose id is not `claim_id` or `policy_id`, and look at the arguments the model sent.

## Not done, and not part of building the twenty

- **Coverage Check with the wording as documents.** With the two wordings of [policy-library](policy-library) as PDF files in a knowledge source, the agent quoted every clause exactly, but its save was refused in every run. The insurer has since been changed to read a plain-word value as its fixed choice. The test has not been repeated since.
- **One real trigger.** Every "Workflow" agent here is built as a chat agent and a person sends the message. An event or a clock has not yet started one of them on a cluster, in the chat form or in the workflow form.
- **The desks against the real agents.** All eight desks are tested against a stand-in agent that returns the right answers. None has yet been pointed at the agents on a cluster.
- **The Arabic letter** of Claims Correspondence has not been read by a reader of Arabic.
