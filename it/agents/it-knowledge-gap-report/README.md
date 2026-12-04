# IT Knowledge Gap Report

Drafts the report of one knowledge gap, a topic the weekly gap scan found questions on with no how-to page linked, against the gap rules IT-KG-1 to IT-KG-4, one row for each rule, so that the knowledge manager decides whether a page is written: the question that states the topic most plainly and the one whose reply holds the answer, each picked by a model with the words it rests on, the count of questions closed in the last 30 days, and whether the help pages already hold a page on the topic, each with the sentence of the company's service desk system. It writes no page and changes none.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when the weekly gap scan finds a knowledge gap |
| How people meet it | Work Room, Automations, with the form; the knowledge manager reads the result |
| Reads from | The company's service desk system: a knowledge gap's question (its topic and its questions, numbered, each with what was asked and answered), then the gap with the model's picks measured, the count in 30 days and the page it names, in two reads |
| Changes | Saves a draft knowledge gap report. The gap is unchanged; no page is written or changed, and no one is written to. |

## What it does

- Reads the knowledge gap's question, every time: its topic, and for the question and the answer what is asked and the closed list of the gap's questions, each by number with what was asked and what was answered. The question names no person.
- Has a model pick the one that states the question most plainly and the one whose reply holds the answer, or none, with the words each pick rests on. The model writes nothing else.
- Reads the gap with the picks measured, and writes one row for each rule, IT-KG-1 to IT-KG-4, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, calls for a page, too few, no page or page exists.
- Marks the answer none fits where every reply only passes the question on, so that no answer is made up.
- Gives the system's count of questions closed in the last 30 days against the three that call for a page, and the how-to page the gap names on the same topic.
- Saves the knowledge gap report as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write a page, change a page or write to the staff.
- Give an answer no reply holds.
- Count the questions itself or search the help pages for a page of its own choosing.
- Weigh whether the answer given was right.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft knowledge gap report. For the knowledge manager. No page written.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Knowledge Gap Report".
- **The form.** One field, "Knowledge gap": the knowledge gap's id.
- **What else starts it.** A webhook. When the weekly gap scan finds a knowledge gap, the arrival `gap-scan` calls the workflow's webhook with the knowledge gap's id. On the simulated company, `POST /admin/simulate/gap-scan` makes one arrive, numbered from `KGR-5911`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `KGR-4901`: Four people asked how to add a shared calendar in a month, one reply holds the steps, and no page covers it. Proposal: for the knowledge manager, check the report and decide whether a how-to page is written.
- `KGR-4902`: Three people asked how long a password must be though a page on passwords exists. Proposal: for the knowledge manager, the help pages hold a page on the topic: decide whether that page is changed and no new one written.
- `KGR-4903`: Two questions in a month on moving the expense app, and one older: not yet enough to call for a page. Proposal: for the knowledge manager, too few questions in 30 days: no page is called for yet.
- `KGR-4904`: Three questions on wireless for visitors, each passed to the network team: the report gives no answer. Proposal: for the knowledge manager, no reply holds the answer: ask the support group for it before a page is written.
- `KGR-4905`: Automatic replies on a shared mailbox: one reply says to publish the steps now, and nothing is published. Proposal: for the knowledge manager, check the report and decide whether a how-to page is written.
- `KGR-4999`: the system holds no such knowledge gap. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The knowledge manager checks the report and decides whether a how-to page is written, whether a page that exists is changed, or whether the topic waits for the next scan. The agent decides nothing, writes to no one and changes nothing.
