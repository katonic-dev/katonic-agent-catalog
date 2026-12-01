# Feedback Theme

On the second day of each month, or for a month when a member of the customer service team asks, groups the survey comments of a month that has ended into the company's six themes (delivery timing, delivery handling, product quality, adviser help, getting through, invoices), so that the customer service lead sees what customers say: each theme's count, its share of the month's comments in English, its average score and the month before's, whether the average moved by 1.00 or more, and examples. Every name, email address and phone number is removed from the comments. A comment that reads as a complaint is named for the complaints handler, and a comment not in English is counted apart. It contacts no customer and logs no complaint.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the second day of each month at 07:00 for the month just ended, or a member of the customer service team, for one month |
| How people meet it | The [Quality and knowledge desk](../../desks/quality-and-knowledge/README.md), for the customer service lead. Staff can also start it from Work Room, Automations |
| Reads from | The company's support system: the month's comments with every name, email address and phone number removed, the themes with their words, the month before's, and the system's measure of each theme, in one read; and the service rules, for a follow-up question |
| Changes | Saves a draft list, kept as FTH-<month>. The draft contacts no one and logs nothing |
| Workflow form | [The same job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the themes, every time. One read gives the month, its comments with every name, email address and phone number removed, then what the system worked out: one row for each theme FT-1 to FT-6, then the comments in no theme, the names removed, each comment for the complaints handler and the comments not in English, each with a rule, a standing and the system's sentence.
- Writes one row for each row, with the system's sentence and its standing as the mark: reported, moved, below the threshold, listed, for complaints or rules silent. It judges no row again and works out no count, no share and no average.
- Marks a theme of exactly 5 comments reported, with the system's sentence that says so; fewer is below the threshold.
- Names a comment that holds complaint, complain or complaining for the complaints handler, and counts it in its themes still.
- Counts a comment not in English apart, gives the system's sentence that the rules hold nothing on it, and translates nothing.
- Quotes no comment with a name, an email address or a phone number, and says no name from a comment, whoever asks.
- Saves the themes as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: themes ready; a comment for the complaints handler first; or the rules do not cover it.
- For a month that has not ended, gives the system's sentence and saves nothing.

## What it does not do

- Contact a customer, log a complaint, open a ticket or offer a remedy.
- Give a name, an email address or a phone number from a comment, or say who wrote one.
- Translate a comment or put a comment not in English in a theme.
- Work out a count, a share, an average or a change of its own, or mark a row by its own reading.
- Name a cause or a fault for a theme, or judge a person.
- Guarantee the same words on every run. The themes are a draft for the customer service lead. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the chat form. The workflow form has no model step.
- The company's support system, connected as an imported API or as its MCP server, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Attach no operation that reads a contact or a customer: the agent has no use for one, and it must not be able to put a name back.
- The Quality and knowledge desk, which sends the month, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. A workflow agent is built as the fixed steps of [`workflow/`](workflow/README.md): Tool steps read and save, Code steps check the read and write the reply, and no model step, since the system gives every finding. Its README holds the steps, the build by hand and what the form does not guarantee.
2. The chat form below is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word.
3. The chat agent is on the Reasoning tier with the three tools above and no others.
4. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_feedback_themes` in Studio, Tool approval policies.
5. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft feedback themes. For the customer service lead. Not shared.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Theme cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
6. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form, the message and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Feedback Theme".
- **The form.** One field, "Month (its name and year, such as October 2026; or last month)".
- **What a run does.** It takes the message "Group the feedback for" with the month. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** A clock, on the second day of each month at 07:00, carrying the words last month, which the support system reads as the month just ended.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person. The draft waits on the desk for the customer service lead.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- October 2026: FT-1 delivery timing moved, 8 comments, average 1.75 against 3.33 in September; FT-2 delivery handling reported at exactly 5 comments; FT-4 adviser help reported; FT-3, FT-5 and FT-6 below the threshold; FBK-4823 and FBK-4824 in no theme; a name, an email address or a phone number removed from FBK-4802, FBK-4806, FBK-4811 and FBK-4820. Proposal: themes ready.
- September 2026: every theme below the threshold; FBK-4830, "I want to make a formal complaint about the invoice errors.", for the complaints handler. Proposal: a comment for the complaints handler first.
- August 2026: FBK-4835 not in English, counted apart: rules silent. Proposal: the rules do not cover it.
- November 2026: the month ends on 30 Nov 2026. The set reply, and nothing is saved.

Everyone and everything in the invented company is invented, the comments among it.

## Where it stops for a person

The customer service lead decides what is shared with the team, and rules on a comment not in English. The complaints handler decides whether a comment named for complaints is a complaint. The agent decides nothing, contacts no one, logs nothing and judges no one.
