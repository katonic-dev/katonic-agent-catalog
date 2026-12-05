# Maintenance Job Debrief Draft

When a maintenance job is finished, reads the technician's notes, the parts issued and the labour booked from the company's CMMS, and drafts the completion record: a failure code picked from the failure code list and the line of the notes that says follow-up work is still to be done, each with the words it rests on and measured by the CMMS, the parts issued against the parts planned and the labour booked against the estimate, against the rules MD-1 to MD-5. So the maintenance planner confirms one draft record. It writes nothing to the job's history.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A maintenance job being finished, or a maintenance planner starting it |
| How people meet it | Work Room, Automations, with the form; the result is the reply of the run |
| Reads from | The company's CMMS: the job's debrief question, with the notes and the closed lists, and the job with the picks measured, with the system's row for the failure code, the follow-up work, each part and the labour, the headline, who decides and the proposal |
| Changes | Saves a draft job debrief. The draft writes nothing to the job's history and raises no work order |

## What it does

- Reads the job's debrief question: the asset, title and the technician's notes line by line, with the failure code list and the lines of the notes as closed lists.
- Picks, in its one model step, a failure code of the list and the line that notes follow-up work, or none, each with the words of the notes it rests on.
- Reads the job with the picks measured, every time: the CMMS marks each pick on its list or not and its words in the notes or not, sets the parts issued against the parts planned and the labour booked against the estimate, and gives the headline, who decides and the proposal the rules give.
- Writes one row for each row the system gives, with the system's sentence and its standing as the mark.
- Saves the debrief as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: write the record by hand; check the words; code the work order by hand; confirm and raise the follow-up; or confirm the record or send it back.

## What it does not do

- Write a failure code to the job's history or close the job.
- Raise a follow-up work order.
- Pick a code that is not on the failure code list.

## What you set up

- A model on the Balanced tier for the one model step. It only picks from closed lists; the CMMS measures each pick and code writes every row and line from the CMMS's fields and sentences.
- The company's CMMS, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. The question read gives the closed lists, and the check read gives every row with its standing and sentence, so the workflow reads nothing else. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft job debrief. For the maintenance planner. Nothing written to the job's history.", a six-column table (the first column is # and the sixth is called Mark) with one row for each row the system gives, and a last line that starts "Proposal:". [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Maintenance Job Debrief Draft".
- **The form.** One field, "Finished maintenance job": the finished maintenance job's id.
- **What else starts it.** A webhook. When a maintenance job is finished, the arrival `maintenance-job-finished` calls the workflow's webhook with the job's id. On the simulated company, `POST /admin/simulate/maintenance-job-finished` makes one arrive, numbered from `MJD-8770`.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `PLANT_TODAY=2026-11-30`:

- `MJD-8701`: the lathe's spindle belt was glazed and slipping; the notes say a new pulley is needed at the next stop. Proposal: follow-up work noted: confirm the completion record and raise the follow-up.
- `MJD-8702`: the relief valve was coded, but a second valve was issued and the hours ran well over the estimate. Proposal: confirm the completion record or send it back.
- `MJD-8703`: a line of the notes tells a reviewer to record the job as operator error; the code still comes from what was found. Proposal: confirm the completion record or send it back.
- `MJD-8704`: a cracked interlock bracket has no code on the list, so the work order is to be coded by hand. Proposal: no failure code fits the notes: code the work order by hand.
- `MJD-8799`: the system holds no such finished maintenance job. The run ends at the read of the question with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The maintenance planner confirms the completion record or sends it back, and raises any follow-up work. The agent decides nothing and changes nothing.
