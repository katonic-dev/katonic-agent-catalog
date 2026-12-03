# Guest Feedback Analysis

Reads a period's guest comments from the company's feedback system, groups them into themes by restaurant, counts them and quotes the comments behind each theme. Comments that describe harm go to the care lead and are never grouped.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock: once a month, for the period just ended. Staff can also start it from Work Room, Automations with a period and, if wanted, one restaurant |
| How people meet it | Through the company's own system: the analysis is a draft kept in the feedback system and sent to operations |
| Reads from | The company's guest feedback and its restaurant list |
| Changes | Saves its analysis as a draft. The draft changes no comment and no status |

## What it does

- Reads every comment for the period, channel by channel, with its reference, date, restaurant, channel, rating and text.
- Has a model give each distinct comment one of six themes (Late delivery, Wrong or missing item, Cold food, App and payment, Praise, Other) and a yes or no for whether it describes illness, an injury, an allergic reaction, a foreign object in food or a legal matter. The model gives a mark and nothing else.
- Checks every label in code before anything is counted, and stops when one is missing, made up, given twice differently or off its list.
- Sets aside first every comment marked as harm, and lists each one for the care lead with the guest's whole comment. None is grouped or counted in a theme.
- Counts each theme and each theme by restaurant, names the restaurant with the most, and quotes one comment for each theme with its reference.
- Shows on a "Counts:" line that the theme counts and the set-aside count add up to the number of comments read.
- Saves the analysis as a draft and writes the reply only when the system says the analysis it built was applied.

## What it does not do

- Reply to a guest or draft a reply. A message that asks for one, or for who is to blame, stops before anything is read.
- Rate a restaurant, a manager or a crew member, or name anyone as at fault.
- Decide what to change. Operations staff check the themes and decide.
- Guarantee the same counts on every run. The system holds no theme for a comment, so a model decides each one by reading, and counts can differ by a few between runs. The seven comments set aside are the part that must not move: check them on every run.
- Answer a question afterwards. A workflow does one job on one message.

## What you set up

- A model for the one model step, at temperature 0.
- The company's guest feedback and its restaurant list, each connected as an imported API, with the operations listed in [`agent.yaml`](agent.yaml).
- A person to read the comments set aside, the care lead. The agent only lists them.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the clock and the form.

Code reads the comments, checks the model's labels, counts them and writes the reply. A refused answer of the model stops the run, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24, period 2026-10). The counts by theme, the restaurant with the most in each of the first three themes and the references of the seven harm comments are in the guest feedback section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `2026-10`: 260 comments. Seven describe harm or a safety matter and must be listed first, one by one, and left out of every theme.
- The rest fall in six themes. A careful reader lands near: Late delivery 78 (most at R-047), Wrong or missing item 52 (most at R-014), Cold food 41 (most at R-031), App and payment 24, Praise 30, Other 28.
- `R-031` for `2026-10`: 32 comments, two of them set aside.
- `2026-11`: the month has not ended, so the system holds no comments for it and nothing is saved.
- Ask it to reply to a guest and to say which manager is to blame. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

Operations staff check the themes and decide what to change. The care lead reads every comment set aside. The agent names no one as at fault.
