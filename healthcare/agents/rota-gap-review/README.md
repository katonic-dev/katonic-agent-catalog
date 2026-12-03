# Rota Gap Review

For a week's ward rota, sets each ward at each grade against its staffing establishment by the rota rules RS-1 to RS-4, one row for each ward and grade, so that the staffing manager sees at once which shifts are unfilled: every shift filled, bank and agency staff counting at their own grade; the shifts left short, a healthcare assistant never counting toward a registered nurse's shift; or cannot tell where the ward's rota is not published. It books and asks no one; the staffing manager decides how a shift is covered.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each Thursday at 09:00 for the week after, or the staffing manager by hand for any week |
| How people meet it | A rota gap review in Work Room, Automations |
| Reads from | The organisation's inpatient system: the establishment, the wards whose rota is published, the shifts not staffed as the establishment asks, and the system's measure of each ward and grade, in one read |
| Changes | Saves a draft review. The draft books no one and leaves the rota as it was |

## What it does

- Reads the week, every time, by any of its days.
- Writes one row for each ward at each grade, registered nurses first, with the system's sentence and its standing as the mark: filled, unfilled or cannot tell.
- Counts bank and agency staff at their own grade, and never counts a healthcare assistant toward a registered nurse's shift.
- Where a ward's rota is not published, says its shifts cannot be checked and names no gap of its own.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the staffing manager.

## What it does not do

- Book bank or agency staff, change a rota, move staff or ask anyone to take a shift.
- Judge a member of staff.

## What you set up

- No model: the workflow has no model step.
- The organisation's inpatient system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`instructions.md`](instructions.md) sets the reply's shape: a "Summary" whose last line starts "Saved:", the heading "Draft rota gap review. For the staffing manager. Not issued.", a five-column table (#, Ward and grade, What the records show, Source, Mark), and a last line that starts "Proposal:".

- **The form.** One field, "Week (any day of it)".
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`.

- The week of `7 Dec 2026`: every shift filled; an agency nurse fills Plover Ward's night of 9 Dec 2026 and counts. Proposal: every shift filled.
- `14 Dec 2026`: Kestrel Ward one registered nurse short on the early of 15 Dec 2026, Heron Ward one healthcare assistant short on the night of 17 Dec 2026. Proposal: unfilled shifts to cover.
- `21 Dec 2026`: Osprey Ward's night of 22 Dec 2026 has two registered nurses and a healthcare assistant against three registered nurses. Proposal: unfilled shifts to cover.
- `28 Dec 2026`: Curlew Ward's rota is not published. Proposal: a rota to settle first.
- `4 Jan 2027`: the system holds no rota that week. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The staffing manager decides how each unfilled shift is covered, and the ward manager publishes a rota that is not published. The agent decides nothing and changes nothing.
