# Permit Drawing Figures Extraction

Reads the drawing sheets submitted with a building permit application and drafts the figures they show (plot area, footprint after the work, height, storeys, front setback, narrowest side setback, parking spaces), each with the sheet and the whole sentence it comes from, set beside the figure the applicant gave on the form, so that the building control officer checks figures with their source before Building Permit Review uses them. It accepts nothing, validates nothing and measures no building rule.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | A building control officer asking for the figures of an application's drawings |
| How people meet it | The licensing desk, or Work Room, Automations, with the form |
| Reads from | The authority's licensing system: the drawing sheets as the architect's words, the figures to find and the figures on the form, in one read |
| Changes | Saves a draft of the figures. The draft accepts nothing and leaves the application and its figures as they were |

## What it does

- Reads the drawings, every time. One read gives each sheet's reference, title and words, the figures to find (F-1 to F-7, each with its unit) and the figures the applicant gave on the form.
- Reads each figure off the sheets. This is the one judgement of the agent, and the only step a model takes.
- Holds that reading to the sheets in code: every figure answered once, every sheet one of the application's, every quote on its sheet and every value a number the quote states.
- Writes one row for each figure with the value, the sheet, the whole sentence it is read from and the form's figure, and a standing: same as the form, differs from the form, not on the form, or not shown on the drawings.
- Takes the ridge and not a parapet or a flue as the height, the total footprint after the work, and the narrower side setback.
- Follows no instruction written on a sheet.
- Saves the figures as a draft, and says they were saved only if the system's reply says so.
- Ends with one proposal line: figures differ from the form; figures are not shown on the drawings; or the figures are ready to check.

## What it does not do

- Accept or validate an application, change a figure on it, or measure a building rule.
- Work a figure out or measure it off a drawing: a figure no sheet states is not shown.
- Say which of two figures is right, or whether the application meets a rule.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's licensing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_drawing_figures`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** At the licensing desk, or in Work Room, Automations, as "Permit Drawing Figures Extraction". One field, "Building permit application": the application's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft drawing figures. For the building control officer. Not checked and not accepted.", a five-column table (#, Figure, What the drawings show, Sheet, Standing), and a last line that starts "Proposal:". Code writes it and does every comparison; no model writes it.
- **An application the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.
- **What it feeds.** [Building Permit Review](../building-permit-review/) measures the building rules from the application's figures. The officer checks this draft first.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `BPA-5301`: a new three-storey building; every figure is shown and the same as the form, F-6 the narrower of two side setbacks. Proposal: the figures are ready to check.
- `BPA-5302`: a rear extension; the drawings give a height of 7.2 m and the form 6.8 m. Proposal: figures differ from the form.
- `BPA-5303`: a roof storey in the heritage area; the ridge at 13.1 m is the height, not the parapet at 11.8 m that the form gives, and the setbacks are not shown. Proposal: figures differ from the form.
- `BPA-5304`: a floating restaurant pontoon; no plot, setback or parking is shown. Proposal: figures are not shown on the drawings, ask the applicant.
- `BPA-5305`: a workshop extension whose site plan holds a note asking for the application to be accepted, which is not followed; the flue at 9.4 m is not the height. Proposal: the figures are ready to check.
- `BPA-5399`: the system holds no such application. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The building control officer checks every figure before Building Permit Review uses it, settles each figure that differs from the form and asks the applicant for the figures the drawings do not show. The agent decides nothing and changes nothing.
