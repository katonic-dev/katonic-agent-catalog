# Delayed Bag Follow-Up List

Lists the open delayed bag files of one station, oldest first, for the baggage services manager: each bag's age, last scan and the next step of the tracing procedure.

| | |
|---|---|
| Type and form | Workflow, request and response |
| What starts it | The baggage services manager asking for one station, from Work Room or by a call from another system |
| How people meet it | Work Room, Automations, where staff start it with the form and read the result |
| Reads from | The airline's passenger system: one read of the station's open bag files with the next step for each |
| Changes | Saves a draft bag follow-up list on the station. It closes and declares nothing |

## What it does

- Reads the open delayed bag files reported at one station, with the scans recorded since and the airline's tracing procedure TR-1 to TR-4.
- Gives one row for each open file, oldest first: the bag, its age since the report, its last scan and the station holding it.
- Names the next step the procedure gives: trace by tag, search by contents, forward a found bag, or declare the bag lost on day 21.
- Marks a file with no day of report recorded cannot tell and leaves a closed file out.
- Saves the list as a draft and proposes what the baggage services manager looks at first.

## What it does not do

- Close a file, declare a bag lost or arrange a delivery.
- Write to the passenger, promise a delivery day or assess a claim.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the passenger system's fields and sentences.
- The company's passenger system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow in the form the builder's YAML editor takes. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft delayed bag follow-up list. For the baggage services manager. Not a closure or a declaration of loss.", a five-column table (the first column is # and the fifth is called Mark) with one row for each open bag file, and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Delayed Bag Follow-Up List".
- **The form.** One field, "Station": the station's id, such as STN-00.
- **What else starts it.** Another system can start it by a call with the station's id, for example each morning for each station with a bag service office.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `AIRLINE_TODAY=2026-11-30`:

- `STN-11`: a bag on day 21 with no scan; one found; bags to declare lost.
- `STN-12`: a found bag and one on day 5; found bags to forward.
- `STN-14`: a file with no day of report; bag files to complete.
- `STN-13`: one bag a day old; bags in tracing.
- `STN-99`: not held: the system's own words, and nothing saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The baggage services manager decides when a bag is declared lost and how a found bag is forwarded, and has a file with no day of report completed.
