# Obligation Control Mapping

Reads a business line's obligations against the control library and prepares the mapping review, so that the control owners decide each link from a complete picture: one row for each obligation with its controls, a link to a retired obligation, or the controls that share its topic, proposed, each with the sentence of the company's compliance system, and the controls linked to no live obligation. Every law and regulator here is simulated. It makes no link.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The compliance system, when a business line's mapping review is opened |
| How people meet it | Work Room, Automations, with the form; the compliance officer reads the result |
| Reads from | The company's compliance system: the mapping review as opened, the obligations register, the control library, the topics of the controls and the links, in one read |
| Changes | Saves a draft obligation control map. The obligations register, the control library and the links are unchanged; no link is made or removed. |

## What it does

- Reads the mapping review, every time. One read gives the review as opened (the business line) and what the system worked out: one standing and one sentence for each obligation.
- Writes one row for each obligation of the line, with the system's sentence and its standing as the mark: retired link, no control or linked.
- Names the controls linked to each obligation, with their owners.
- Proposes, for a live obligation with no control, the controls that share its topic.
- Lists the controls linked to no live obligation across the library.
- Saves the obligation control map as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Make, accept or remove a link.
- Say a control meets an obligation.
- Change the obligations register or the control library.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the compliance system's fields and sentences.
- The company's compliance system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft obligation control map. For the compliance officer and the control owners. No link made.", a five-column table (#, Obligation, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Obligation Control Mapping".
- **The form.** One field, "Mapping review": the mapping review's id.
- **What else starts it.** A webhook. When a business line's mapping review is opened, the arrival `mapping-review` calls the workflow's webhook with the mapping review's id. On the simulated company, `POST /admin/simulate/mapping-review` makes one arrive, numbered from `RXMR-9901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's risk and compliance systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `RXMR-9401`: Press guarding is linked twice, once to the retired old standard; noise at work has no control at all. Proposal: for the control owners, a control is linked to a retired obligation: decide whether to remove the link.
- `RXMR-9402`: Lifting equipment examinations have no control; two machinery controls share the topic and are proposed. Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link.
- `RXMR-9403`: Credit terms and quoted prices have no control; the price change approval shares the pricing topic. Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link.
- `RXMR-9404`: The group-wide payment and bribery obligations both have controls. Proposal: for the compliance officer, every live obligation of the line has a control: check the controls linked to no obligation.
- `RXMR-9405`: Work at height and site induction have no control, and nothing in the library is close. Proposal: for the control owners, a live obligation has no control: accept or decline each proposed link.
- `RXMR-9199`: the system holds no such mapping review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The control owners accept or decline each proposed link and decide whether a link to a retired obligation is removed. The agent decides nothing, writes to no one and changes nothing.
