# Interruption of Studies Request Check

Reads a request to interrupt studies against the interruption rules ISR-1 to ISR-5, so that the registry officer sees at once whether the request holds and what follows from it: the length, when the request was made and the evidence, each met, not met or cannot tell, then the share of the year's fee charged and, for a sponsored student, the day the interruption must be reported to the immigration authority, with the sentence of the university's records system. It never approves the interruption.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The registry, when a student asks to interrupt studies, or the registry officer |
| How people meet it | Work Room, Automations, with the form; the registry officer reads the result |
| Reads from | The university's records system: the interruption request as held, the student's fee status and sponsorship, and the system's measure of each rule, in one read |
| Changes | Saves a draft interruption request check. The request is unchanged; no interruption is approved, no fee account is changed and nothing is reported. |

## What it does

- Reads the interruption request, every time. One read gives the request as held (the student, the grounds, the start, the length, the day received and any evidence) and what the system worked out: one standing and one sentence for each rule.
- Writes one row for each rule, ISR-1 to ISR-5 in order, with the system's sentence and its standing as the mark.
- Lists the fee effect, the share of the year's fee for the term the interruption starts in, and the visa effect for a sponsored student.
- Marks evidence said to follow as cannot tell.
- Saves the interruption request check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the registry officer.

## What it does not do

- Approve or refuse an interruption, or write to a student.
- Change a fee account, or report to the immigration authority.
- Judge the grounds of a request.
- Add up or work out a figure of its own.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the records system's fields and sentences.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft interruption request check. For the registry officer. Not issued.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Interruption of Studies Request Check".
- **The form.** One field, "Interruption request": the interruption request's id.
- **What else starts it.** A call. The registry calls the workflow's API with the request's id when a student asks to interrupt studies. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `IRQ-7101`: Agnes Whitlow: 6 months on health grounds with a letter, asked in time: every rule met; 25% of the fee. Proposal: for the registry officer, every rule met, with the effects listed.
- `IRQ-7102`: Zainab Corrin: exactly 12 months, sponsored: met, with a visa effect by 25 Nov 2026. Proposal: for the registry officer, every rule met, with the effects listed.
- `IRQ-7103`: Lior Fennick asks for 18 months: ISR-1 not met. Proposal: for the registry officer, rules not met.
- `IRQ-7104`: Joss Penwick asks 45 days after the interruption started: ISR-2 not met. Proposal: for the registry officer, rules not met.
- `IRQ-7105`: Rasmus Ottley, sponsored: evidence to follow (cannot tell), reportable by 20 Nov 2026. Proposal: for the registry officer, evidence to confirm.
- `IRQ-7199`: the system holds no such interruption request. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The registry officer decides whether the interruption is approved and waits for any evidence said to follow; the student finance office makes any change to the fee account; the sponsor compliance officer reports a sponsored student's interruption. The agent decides nothing and writes to no one.
