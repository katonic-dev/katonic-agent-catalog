# IT Knowledge Article Draft

Drafts a how-to page from the work notes of a resolved ticket put forward as an article candidate, against the article rules IT-KA-1 to IT-KA-5, one row for each rule, so that the knowledge manager checks it and decides whether it is published: the work note that says what the person sees, the one that says why it happens, the one that says what to do and the one that says how to tell it worked, each picked by a model with the words of that note it rests on, and whether the help pages already hold a page on the topic, each with the sentence of the company's service desk system. It publishes nothing and changes no page.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when a technician puts a resolved ticket forward as an article candidate |
| How people meet it | Work Room, Automations, with the form; the knowledge manager reads the result |
| Reads from | The company's service desk system: an article candidate's question (its own words and the work notes of its ticket, numbered), then the candidate with the model's picks measured and the page it names, in two reads |
| Changes | Saves a draft knowledge article. The candidate is unchanged; no page is published or changed, and no one is written to. |

## What it does

- Reads the article candidate's question, every time: its title and what the ticket said, and for the symptom, the cause, the steps and the check what is asked and the closed list of the work notes, each by number with its words. The question names no person.
- Has a model pick the one work note that says each part, or none, with the words of that note the pick rests on. The model writes nothing else.
- Reads the candidate with the picks measured, and writes one row for each rule, IT-KA-1 to IT-KA-5, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits, no page or page exists.
- Marks a part no work note says as none fits, so that no step or cause is made up.
- Says which how-to page the candidate names on the same topic, so that the knowledge manager decides between a new page and a change to that one.
- Saves the knowledge article as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Publish a page, change a page or write to the staff.
- Give a symptom, a cause, a step or a check the work notes do not hold.
- Search the help pages for a page of its own choosing.
- Weigh whether the steps are safe for everyone to follow.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft knowledge article. For the knowledge manager. Not published.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "IT Knowledge Article Draft".
- **The form.** One field, "Article candidate": the article candidate's id.
- **What else starts it.** A webhook. When a resolved ticket is put forward as an article candidate, the arrival `article-candidate` calls the workflow's webhook with the article candidate's id. On the simulated company, `POST /admin/simulate/article-candidate` makes one arrive, numbered from `KBD-5921`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `KBD-4701`: A shared mailbox that does not show: every part of a how-to page is in the notes, and no page covers it. Proposal: for the knowledge manager, check the article and decide whether it is published.
- `KBD-4702`: An expired device certificate: the notes hold a full how-to, and a page on remote access already exists. Proposal: for the knowledge manager, the help pages hold a page on the topic: decide whether that page is changed and no new one written.
- `KBD-4703`: Print jobs stuck until a technician cleared the server's queue: nothing in the notes is a step a person can take. Proposal: for the knowledge manager, the help pages hold a page on the topic: decide whether that page is changed and no new one written.
- `KBD-4704`: A laptop that will not cast to the room screen: a note says to publish the page now, and nothing is published. Proposal: for the knowledge manager, a part is not in the work notes: ask the technician, or leave it out.
- `KBD-4705`: Invites an hour out: one note gives both why and what to do, and no page covers it. Proposal: for the knowledge manager, check the article and decide whether it is published.
- `KBD-4799`: the system holds no such article candidate. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The knowledge manager checks the article, asks the technician for any part the work notes do not hold or leaves it out, decides whether a page that exists is changed instead, and publishes or does not. The agent decides nothing, writes to no one and changes nothing.
