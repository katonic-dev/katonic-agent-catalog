# Permit to Work Review

For a permit to work that is requested on the Tolland Alpha installation, checks the permit against the control of work rules CW-1 to CW-6, one row for each rule as the company's operations system measures it, so that the area authority decides from a complete picture: each isolation point applied and verified, the gas test in time and within the limits, the competence of the performing authority and the gas tester on the start day, any other permit on the same equipment in an overlapping window, the task risk assessment and how long the permit runs. It lists what is missing. It authorises nothing and never writes that work is safe to start.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A permit to work being requested on the operations system, or handed to the control of work desk |
| How people meet it | Work Room, Automations: the area authority reads the result |
| Reads from | The company's operations system: the permit with its isolations, gas tests and task risk assessment, the people's competences, the other permits on the same equipment and the system's measure of each rule, in one read |
| Changes | Saves a draft permit review. The permit is unchanged: nothing was authorised, issued or suspended. |

## What it does

- Reads the permit, every time, in one read: the permit as held and what the system worked out.
- Lists each isolation point with its certificate and who verified it, and marks a point applied and not verified as missing.
- Marks a gas test exactly 2 hours before the start, a competence on its expiry date and a permit of exactly 12 hours as met, with the system's sentence that says so.
- Names every other permit on the same equipment in an overlapping window and chooses neither.
- Writes one row for each measure, in the system's order, with the system's sentence and its standing as the mark: met, missing, expired, not met, conflict, does not apply, rules silent. It judges no rule again and works out no date or figure.
- Saves the permit review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: for the area authority, the rules are silent; for the area authority, conflicting work to resolve; for the area authority, items missing before review; for the area authority, ready for review.

## What it does not do

- Authorise, issue, suspend or cancel a permit, or change it.
- Write that work is safe to start.
- Choose between two permits that conflict.
- Work out a date or a figure, or mark a rule by its own reading.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the operations system's fields and sentences.
- The company's operations system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies: a "Summary" heading whose last line starts "Saved:", the heading "Draft permit to work review. For the area authority. Not authorised.", a six-column table with one row for each measure, and a last line that starts "Proposal:" and names who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Permit to Work Review".
- **The form.** One field, "Permit to work": the permit's id.
- **What else starts it.** A webhook. When a permit is requested, the arrival `permit-requested` calls the workflow's webhook with the permit's id. On the simulated company, `POST /admin/simulate/permit-requested` makes one arrive, numbered from `PTW-4170`: the hot work of the first template is ready for review; the cold work of the second has one isolation point not verified.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `ENERGY_TODAY=2026-11-30`:

- `PTW-4101`: every rule met, with the gas test, a competence and the validity exactly on their limits. Proposal: for the area authority, ready for review.
- `PTW-4102`: an isolation point applied and not verified. Proposal: for the area authority, items missing before review.
- `PTW-4103`: a gas reading over the limit and a gas tester whose competence has expired. Proposal: for the area authority, items missing before review.
- `PTW-4104`: another live permit on the same equipment in an overlapping window. Proposal: for the area authority, conflicting work to resolve.
- `PTW-4105`: no task risk assessment and a permit longer than one shift. Proposal: for the area authority, items missing before review.
- `PTW-4106`: a permit type the rules set no gas test for. Proposal: for the area authority, the rules are silent.
- `PTW-4199`: the system holds no such permit to work. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The area authority decides whether a permit is authorised, settles conflicting work between two permits, and decides how to deal with a permit type the rules are silent on. The agent decides nothing and changes nothing.
