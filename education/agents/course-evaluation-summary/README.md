# Course Evaluation Summary

Summarises one module's evaluation for the term, so that the module leader reads the results in the policy's terms: the responses and the response rate, the mean score and share agreeing for each question, any comments that name a person and any late responses, each with the sentence of the university's records system, then one row for each comment theme ET-1 to ET-6 with the comments that raise it and the students' own words. A model step gives each comment its theme; code holds the answer to the comments and writes every row. It withholds what the policy withholds, changes nothing and contacts no one.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | The quality office, when a module's survey closes, or a module leader |
| How people meet it | Work Room, Automations, with the form; the module leader and the quality officer read the result |
| Reads from | The university's records system: the evaluation as held, the system's measure of each rule of the policy, the comment themes and the comments that may be summarised, in one read |
| Changes | Saves a draft evaluation summary. The evaluation is unchanged; nothing is published and no one is contacted. |

## What it does

- Reads the evaluation, every time. One read gives the responses, the comments that may be summarised, the comment themes ET-1 to ET-6 and what the system worked out: one standing and one sentence for each rule CE-1 to CE-5.
- Writes one row for each rule, CE-1 to CE-5, with the system's sentence and its standing as the mark: reported, read with care, withheld, to the quality officer, rules silent or does not apply. It works out no count, rate or mean of its own.
- Gives each comment that may be summarised one theme, the theme of its first sentence, and writes one row for each theme with the comments that raise it and the students' own words from that sentence.
- Withholds every result where fewer than 5 students responded, and never repeats the words of a comment that names a person.
- Marks responses received after the survey closed, which the policy says nothing of, as rules silent.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides: the module leader or the quality officer.

## What it does not do

- Change a module, a mark or a member of staff's record, or publish the results.
- Repeat the words of a comment that names a person, or say who it names.
- Report a result the policy withholds.
- Work out a count, a rate or a mean of its own, or judge the teaching.

## What you set up

- One model step, at the reasoning tier, temperature 0 and no tools: it gives each comment the records system lets be summarised one theme, the theme of its first sentence. Code holds its answer to the comments and writes every row and line; the model writes none of the reply.
- The university's records system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft course evaluation summary. For the module leader and the quality officer. Not issued.", a five-column table (#, Rule or theme, What the evaluation shows, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Course Evaluation Summary".
- **The form.** One field, "Course evaluation": the evaluation's id.
- **What else starts it.** A call. The quality office calls the workflow's API with the evaluation's id when a module's survey closes. The simulated university has no arrival for it: start it from Work Room, Automations, or call the API with one of the cases below.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated university at its starting data, started with `UNI_TODAY=2026-11-30`:

- `CEV-5801`: Programming Fundamentals: 16 of 40 responded, every rule reported or does not apply, five comments over five themes. Proposal: for the module leader, the summary is ready to read.
- `CEV-5802`: Principles of Marketing: 21 of 120 responded, 17.5%, under 20%: CE-2 read with care. Proposal: for the module leader, results to read with care.
- `CEV-5803`: Studio Practice 1: 4 responses, fewer than 5: the results and comments are withheld. Proposal: for the quality officer, too few responses to report.
- `CEV-5804`: Financial Accounting: CMT-58042 names a member of staff and goes to the quality officer by id. Proposal: for the quality officer, a comment that names a person.
- `CEV-5805`: Early Modern Europe: 3 responses received after the survey closed: CE-5 rules silent. Proposal: for the quality officer, the rules do not cover it.
- `CEV-5899`: the system holds no such evaluation. The run ends at the read with the system's own words, and nothing is saved.

Everyone and everything in the simulated university is made up.

## Where it stops for a person

The module leader reads the summary and decides what changes in the module. The quality officer decides on every comment that names a person, on results withheld for too few responses and on anything the policy does not cover. The agent decides nothing and writes to no one.
