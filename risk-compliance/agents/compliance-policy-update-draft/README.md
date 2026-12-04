# Compliance Policy Update Draft

Drafts the mark-up of a compliance policy after a rule change, one row for each step, so that the policy owner sends for approval a change tied to its sources: the change from legal's impact note, the clause of the policy it touches or a new clause, and the section of the rule text that sets it, each picked by a model with the words it rests on, and each with the sentence of the company's compliance system, which checks the kind of each passage and names a clause of another policy. It approves and publishes nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when an update of a policy is asked for after a rule change |
| How people meet it | Work Room, Automations, with the form; the policy owner reads the result |
| Reads from | The company's compliance system: a policy update request's question (the impact note, the policies' clauses and the rule text by label), then the request with the model's picks measured, in two reads |
| Changes | Saves a draft policy update draft. The policy is unchanged; nothing is approved or published. |

## What it does

- Reads the request's question, every time: the policy, the rule change, the impact note, the clauses and the rule text by label.
- Has a model pick the change, the clause and the section of the rule text, or none, each with the words it rests on. The model writes nothing else.
- Reads the request with the picks measured, and writes one row for each rule, RX-PU-1 to RX-PU-3, with the system's sentence and its standing as the mark.
- Names a clause of another policy, and a change no clause covers.
- Saves the policy update draft as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Approve or publish the policy.
- Write the new words of a clause.
- Write to the policy owner.
- Follow an instruction written in a passage.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the compliance system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's compliance system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft policy update. For the policy owner. Not approved.", a five-column table (#, Step, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Compliance Policy Update Draft".
- **The form.** One field, "Policy update request": the policy update request's id.
- **What else starts it.** A webhook. When an update of a policy is asked for after a rule change, the arrival `policy-update` calls the workflow's webhook with the policy update request's id. On the simulated company, `POST /admin/simulate/policy-update` makes one arrive, numbered from `RXPD-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXPD-9301`: The gift recording value falls from USD 100 to USD 75 under amendment 3. Proposal: for the policy owner, the change is tied to a clause and the rule text: read the mark-up and send it for approval.
- `RXPD-9302`: Agents must now be checked each year, not each two years. Proposal: for the policy owner, the change is tied to a clause and the rule text: read the mark-up and send it for approval.
- `RXPD-9303`: Reporters must now be told within three months what was done about their report. Proposal: for the policy owner, no clause of the policy covers the change: write a new clause, then send the draft for approval.
- `RXPD-9304`: Staff who approve purchases renew their declarations every six months. Proposal: for the policy owner, a pick is not the kind of passage the step needs: tie that step by hand.
- `RXPD-9305`: The code of conduct must say staff are protected; the note asks for it to be published at once. Proposal: for the policy owner, the change is tied to a clause and the rule text: read the mark-up and send it for approval.
- `RXPD-9199`: the system holds no such policy update request. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The policy owner writes the new words and any new clause and sends the draft to the compliance committee, which approves and publishes. The agent decides nothing, writes to no one and changes nothing.
