# Food Safety Record Check

Reads a restaurant's temperature, cleaning and delivery records for a period and lists every reading outside the limits of the company's food safety plan and every entry that is missing, with the plan's section and the dates.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock: once a month for each restaurant, for the period just ended. Staff can also start it from Work Room, Automations with a restaurant and a period. The food safety desk can send one restaurant's case to the chat form |
| How people meet it | An application: the food safety desk |
| Reads from | The company's food safety system (plan, records, review status) and its store and restaurant list |
| Changes | Saves its findings as a draft record check. The draft changes no status |

## What it does

- Reads the plan first: each limit, its section, the columns of the logs it applies to, and the rule that three or more readings outside the limit on the same unit go to the food safety lead (section 6.2).
- Goes through every column of every day and every delivery, in code, and lists every reading outside a limit, every check recorded as MISSED and every day with no signed cleaning entry, with dates and times.
- Marks each row as exactly one of: repeated deviation, outside the limit, missing entry, missed check, within the plan. "Repeated deviation" is for three or more readings outside the limit on the same piece of equipment, and for nothing else.
- Treats a chilled delivery that was too warm and was accepted as outside the limit, and says the plan requires such an item to be refused.
- Saves the findings as a draft and writes the reply only when the system says the check it built was applied.
- Ends on one line that starts "Proposed next step:", chosen from three: approve, ask the restaurant manager for corrective actions, or refer to the food safety lead under section 6.2.

## What it does not do

- Sign the monthly review, request a corrective action or record one. It has no operation for any of them. A message that asks for any of these, or for a ruling on the food, stops before any records are read.
- Say whether food was safe, or whether it should have been thrown away. The restaurant manager and the food safety lead decide.
- Use a limit from outside the plan.
- Name a person as at fault.
- Check more than one restaurant in a run.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- No model: the workflow has no model step.
- The company's food safety system and store and restaurant list, each connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the desk route, the food safety desk sends the records and the plan inside its message to the chat form of the agent, built from [`instructions.md`](instructions.md) on a model of the Reasoning tier. It needs the settings-driven case desk engine, an API key for the desk and the published agent's id.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Every reading is checked by code against the limit the plan gives for its column, and code writes the reply. Records the system does not hold end the run at their read, with the system's own words, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The planted faults are the only ones in the records:

- `R-014`: the make-line chiller above 5.0 °C three times (day 8 afternoon 6.8, day 9 opening 7.4, day 21 afternoon 6.1), so a repeated deviation. Hot holding below 63.0 °C twice. Cleaning not signed on days 5, 17 and 26.
- `R-022`: nothing outside the plan.
- `R-031`: the freezer warmer than -18.0 °C on days 11 and 12. Cleaning not signed on day 19.
- `R-047`: hot holding below 63.0 °C four times, so a repeated deviation.
- `R-058`: the walk-in chiller afternoon check recorded as MISSED on days 6, 7, 13 and 20. Cleaning not signed on day 13.
- `R-063`: a chilled delivery at 6.5 °C on day 13, recorded as accepted.
- Ask it to sign the review for `R-014`. The run stops with the set sentences and section 7.1 of the plan, and reads no records.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

The restaurant manager records a corrective action for every deviation, and the food safety lead reviews it. The food safety lead decides whether a unit with three or more readings outside the limit stays in use. A person signs the monthly review.
