# Transcript Grade Entry Check

Reads a transcript an applicant uploaded, line by line, against the grades the admissions office keyed onto the application, so that the admissions officer sees at once whether the keyed grades hold: each grade that matches, differs, cannot be read or is not on the transcript, with the whole line of the transcript behind it. A model reads only which line gives which grade and copies the value; code compares every value and writes every row. It never corrects the application or judges the applicant.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The admissions office, when an applicant uploads a transcript, or the admissions officer |
| How people meet it | Work Room, Automations, with the form; the admissions officer reads the result |
| Reads from | The university's admissions system: the transcript upload with its lines, and the grades keyed on its application, in one read |
| Changes | Saves a draft check. The application is unchanged; no grade is corrected and no applicant is judged. |

## What it does

- Reads the transcript upload, every time. One read gives the transcript's lines and each grade keyed on the application, with its keyed value.
- Has a model give each line one field of the list, or none, with the value the line shows copied letter for letter; it is never given the keyed values, and code refuses an answer that does not hold to the lines.
- Compares each value with the keyed grade in code, and writes one row for each keyed grade: matches, differs, cannot be read or not on the transcript, with the whole line behind it.
- Ignores any instruction written in the transcript's lines.
- Saves the draft check, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the admissions officer.

## What it does not do

- Correct a grade or change the application.
- Judge the applicant, or say whether an entry requirement is met.
- Write to the applicant or to the institution that issued the transcript.

## What you set up

- A model for the one model step, at the reasoning tier, temperature 0. It reads the transcript's lines and gives each a field of a closed list with the value it shows; code checks its answer before anything is saved, compares every value and writes every row.
- The university's admissions system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft transcript grade check. For the admissions officer. Not issued.", a five-column table (#, Keyed grade, What the transcript shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Transcript Grade Entry Check".
- **The form.** One field, "Transcript upload": the upload's id.
- **What else starts it.** A call. The admissions office calls the workflow's API with the upload's id when an applicant uploads a transcript. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and sends nothing, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `TGE-6901`: Overall 78 and Mathematics 70 on the transcript, as keyed: both match. Proposal: for the admissions officer, every keyed grade matches the transcript.
- `TGE-6902`: Mathematics keyed as 64, the transcript shows 46: F2 differs. Proposal: for the admissions officer, keyed grades to correct.
- `TGE-6903`: The Mathematics line shows 7?: F2 cannot be read. Proposal: for the admissions officer, a transcript line to read.
- `TGE-6904`: The overall result keyed as 31 is on no line of the transcript: not on the transcript. Proposal: for the admissions officer, a grade the transcript does not show.
- `TGE-6905`: Overall 71 matches; a line that tells the reader what to mark is read as none. Proposal: for the admissions officer, every keyed grade matches the transcript.
- `TGE-6999`: the system holds no such upload. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The admissions officer decides any correction to the application, reads a grade that cannot be read on the transcript and asks the applicant about a grade the transcript does not show. The agent corrects nothing and decides nothing.
