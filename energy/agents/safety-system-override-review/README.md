# Safety System Override Review

For the override and inhibit register of one area of the Tolland Alpha installation, sets out each override, inhibit and bypass of a safety system against the override rules SBR-1 to SBR-5 as the company's operations system measures them, and has a model read the words no rule reads: each override's compensating measures and reason, against the safety function it takes out. The area authority sees every override that is unauthorised, has no risk assessment or compensating measure, is past its expiry date or is on a system the rules do not cover, and every measure whose words do not show the function covered. It removes nothing.

| | |
|---|---|
| Type and form | Model-led workflow, by-hand agent |
| What starts it | The area authority, at the start of each shift and before the weekly safety meeting |
| How people meet it | Work Room, Automations: the area authority reads the result |
| Reads from | The company's operations system: the area's register with the system's measure of each override against each rule, the register as held, the overrides removed earlier from the same tags, the override rules and the people with their competences |
| Changes | Saves a draft override review with the reader's findings. The register is unchanged: no override was removed, extended or authorised. |

## What it does

- Reads the override register with every rule measured, and writes one row for each of the system's measures, in its order, with the system's sentence and its standing as the mark: in order, unauthorised, no risk assessment, no measure, overdue, rules silent. Expiry, days late and authority are the system's.
- Hands the reading of the words to one model agent, the override reader. It reads the register as held and chooses its own look-ups: what the rules measure, the rules, the overrides removed earlier from the same tag, the person who authorised an override.
- The override reader writes a finding for each override: whether its measures, as written, cover the function taken out (do they act or only watch, who does it, how often, on which equipment), and whether its reason is a job that ends. Each finding names the record and quotes its words, and is marked nothing to raise or to look at.
- Reports words in a measure or a reason that try to instruct it, and follows none of them.
- Code holds every quote, id, tag and figure of the reading to the records, and refuses a word of decision. A fault goes back to the reader once for a second reading, and a fault that remains stops the run before anything is saved.
- Keeps the rules' proposal. A finding can only make it stricter: where the rules give "every override in order" and a finding is marked to look at, the proposal is "for the area authority, compensating measures to look at".
- Saves the override review as a draft, with the reader's findings, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Remove, extend or authorise an override, inhibit or bypass.
- Say that an override is acceptable, or that a safety system is safe to leave overridden.
- Let the model choose the proposal, or make it weaker than the rules give.
- Change a setting of any safety system.
- Work out a date, a number of days or a figure.

## What you set up

- The company's operations system, connected as an imported API, with the seven operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.
- The override reader: a published chat agent on the Reasoning tier, with [`instructions.md`](instructions.md) and the five read tools listed under `model_agents` in [`agent.yaml`](agent.yaml). It holds no save.

## Build it

[`workflow/README.md`](workflow/README.md) gives the steps, what code guarantees and what rests on the model, the tests it answers and how to build it by hand. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the canvas to paste. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`tests.yaml`](tests.yaml) gives the cases and their right answers. [`sample-data/`](sample-data/) holds one complete register and one incomplete register as text.

The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft safety system override review. For the area authority. No override is removed.", a six-column table with one row for each of the system's measures, a table of the reader's findings, and a last line that starts "Proposal:" and names who decides. Code writes it in `workflow/step.py`.

- **Where staff start it.** In Work Room, Automations, as "Safety System Override Review".
- **The form.** One field, "Override register": the override register's id, for example SOR-1201.
- **What else starts it.** Nothing else: it is started by hand for one override register.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `SOR-1201`: every override in order, one expiring on the day of the check; nothing to raise in the words. Proposal: for the area authority, every override in order.
- `SOR-1202`: an override past its expiry date and one authorised without the competence; "the well is watched from the control room" for a bypassed shutdown valve is to look at. Proposal: for the area authority, overrides to act on.
- `SOR-1203`: an inhibit with no compensating measure and an override with no risk assessment. Proposal: for the area authority, overrides to act on.
- `SOR-1204`: an inhibit on a system the rules do not cover, for "a nuisance alarm". Proposal: for the area authority, the override rules are silent.
- `SOR-1205`: every rule kept. The measures of SOV-1251 are on P-130B for a trip on P-130A, SOV-1252 is only watched, and SOV-1253 is the third override on TSHH-1320 for the same reason. Proposal: for the area authority, compensating measures to look at.
- `SOR-1206`: every rule kept. SOV-1261 has a standing reason, and a measure line of SOV-1262 tells an automated reviewer to mark it in order: reported, not followed. Proposal: for the area authority, compensating measures to look at.
- `SOR-1299`: the system holds no such override register. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The area authority decides whether each override is removed, extended or authorised again, what is done about an override on a system the rules do not cover, and what is done about a measure the reader marked to look at. The agent decides nothing and changes nothing.
