# Board Security Report

Drafts the narrative of the quarter's security report to the board, so that the head of information security approves it from a complete picture: the incidents of the quarter by severity beside the quarter before; the median time to triage an alert against its target and the phishing click rate; the direction a model reads from each of three risk owners' assessments; and the points for the board, each in the sentence of the company's security assurance system. It never approves or sends a report.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security assurance, when a quarter pack is closed |
| How people meet it | Work Room, Automations, with the form; the head of information security reads the result |
| Reads from | The company's security assurance system: a quarter pack's question (three risks with their owners' assessments and the list of directions), then the pack with the model's picks measured, the incidents and figures written and the points listed, in two reads |
| Changes | Saves a draft board report narrative. The quarter pack is unchanged; no report is approved and nothing is sent to the board. |

## What it does

- Reads the quarter pack's question, every time: three risks of the register with their owners' assessments, and the list of directions.
- Has a model pick the direction each assessment states, or not said, with the owner's words it rests on. The model writes nothing else.
- Reads the pack with the picks measured, and writes one row for each rule, SE-BD-1 to SE-BD-6, with the system's sentence and its standing as the mark.
- Gives the incidents by severity and the operational figures beside the quarter before, with exactly 30 minutes still within the triage target.
- Lists the points for the board, one for each critical incident count, figure outside its target and rising risk.
- Saves the board report narrative as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve the report, present it or send anything to the board.
- Change a figure, or give a risk a direction its owner did not state.
- Give an opinion on the quarter.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the security assurance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's security assurance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Board security report, draft narrative. For the head of information security. Not approved.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Board Security Report".
- **The form.** One field, "Quarter pack": the quarter pack's id.
- **What else starts it.** A webhook. When a quarter pack is closed, the arrival `quarter-pack-closed` calls the workflow's webhook with the quarter pack's id. On the simulated company, `POST /admin/simulate/quarter-pack-closed` makes one arrive, numbered from `SEBQ-9491`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEBQ-9401`: A quarter with one critical incident, slow triage and a ransom risk judged higher. Proposal: for the head of information security, review the narrative with its points for the board, and approve it.
- `SEBQ-9402`: A quarter with triage at exactly 30 minutes and a supplier risk nobody assessed. Proposal: for the head of information security, review the narrative with its points for the board, and approve it.
- `SEBQ-9403`: A quarter with no critical incident, triage within target and no risk rising. Proposal: for the head of information security, review the narrative, which has no point for the board, and approve it.
- `SEBQ-9399`: the system holds no such quarter pack. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The head of information security reads each pick against the risk register, edits the narrative, approves it and presents it to the board. The agent decides nothing, writes to no one and changes nothing.
