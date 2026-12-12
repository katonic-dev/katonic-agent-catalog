# Mira

A marketing coordinator with a team of specialist agents. A member of the marketing team asks Mira for anything; Mira passes the request, whole, to the one specialist whose work it is and gives that specialist's reply back unchanged. Mira holds no tool and does no marketing work itself.

| | |
|---|---|
| Type and form | Multi-agent, a manager with specialists |
| What starts it | A member of the marketing team, with any marketing request |
| How people meet it | Chat |
| Reads from | Nothing itself. Its specialists read the company's marketing system |
| Changes | Nothing itself. Four of its specialists save drafts |

## The team

| Specialist | Its work | Saves |
|---|---|---|
| [Market Research Summary](../market-research-summary/README.md) | One research request, answered from the market notes and competitor records on file | A draft report |
| [Content Drafting](../content-drafting/README.md) | One content brief, written as a piece using claims that are usable today | A draft piece |
| [Claim Check](../claim-check/README.md) | A text a person brings, or one claim, checked against the claims register and the brand guide | Nothing |
| [Competitor Brief](../competitor-brief/README.md) | What the company has on file about one competitor | Nothing |
| [Published Content Review](../published-content-review/README.md) | The pieces already published: which state a claim that may no longer be used, and how a piece has done | Nothing |
| [Customer Voice Summary](../customer-voice-summary/README.md) | What customers wrote in the survey comments, by theme, names removed | Nothing |
| [Campaign Results Summary](../campaign-results-summary/README.md) | The results of one campaign with every caution the system gives, or the totals of all campaigns by channel | A draft summary |
| [Win and Loss Summary](../win-loss-summary/README.md) | The closed deals as wins and losses, by product and by competitor, with the reasons recorded | Nothing |
| [Editorial Calendar Check](../editorial-calendar-check/README.md) | What is planned on the editorial calendar, what is open or has no brief or owner, and what is late | Nothing |
| [Audience Analyst](../audience-analyst/README.md) | A question about the audience, answered from the monthly figures with the source, the month and a caution where the source is out of date | Nothing |
| [Audience Cohort Builder](../audience-cohort-builder/README.md) | A cohort counted for a content brief, with its breakdown, the segments it overlaps and any consent flag, or one segment set out | A draft cohort, a count |
| [Content Trends](../content-trends/README.md) | Which sections of the website and which published pieces are rising, falling, steady or too little to say | Nothing |
| [Account Profile](../account-profile/README.md) | One customer company joined across the sources, each fact with its source | Nothing |

Each specialist is an agent of its own, built from its own folder with its own instructions and tests, and each works without Mira. Mira adds one thing: a single place to ask. The team started with three and grows one specialist at a time: build the new agent, pass its tests alone, attach it, add it to the team list in Mira's instructions, and add a routing test. With thirteen, the team list gives one line to each specialist, and a second list names the requests that are easy to send to the wrong one: Content Trends against Published Content Review, Audience Analyst against Campaign Results Summary, Account Profile against Win and Loss Summary, and the others like them.

## What it does

- Chooses one specialist for each message and passes the message on unchanged, with every id and every word of a text to be checked.
- Gives the specialist's reply back unchanged: the same lines, figures and ids, and the same refusal where the specialist declines.
- Keeps a follow-up question with the specialist that answered last.
- Where a message could be two specialists' work, asks which is meant before passing anything on.
- Where a message holds two jobs, does the first and says which is still open.
- Where the team has no specialist for a job, says so and names the ones it has.

## What it does not do

- Write a piece, a finding or a check of its own, or answer a marketing question from its own knowledge.
- Shorten, improve or soften a specialist's reply.
- Publish, post, schedule, send, export or approve anything. No specialist does either.
- Do a job the team has no specialist for.
- Guarantee the routing. Passing a request to the right specialist is an instruction to the model, not a control. The control is that Mira holds no tool, and each specialist holds only its own.

## What you set up

- A model for the Reasoning tier.
- The thirteen specialists, each built and published from its own folder first, with the marketing system connected to each.
- No tool on Mira itself.

## Build it

1. Build and publish [Market Research Summary](../market-research-summary/README.md), [Content Drafting](../content-drafting/README.md), [Claim Check](../claim-check/README.md), [Competitor Brief](../competitor-brief/README.md), [Published Content Review](../published-content-review/README.md), [Customer Voice Summary](../customer-voice-summary/README.md), [Campaign Results Summary](../campaign-results-summary/README.md), [Win and Loss Summary](../win-loss-summary/README.md), [Editorial Calendar Check](../editorial-calendar-check/README.md), [Audience Analyst](../audience-analyst/README.md), [Audience Cohort Builder](../audience-cohort-builder/README.md), [Content Trends](../content-trends/README.md) and [Account Profile](../account-profile/README.md), each from its own folder, and pass each one's tests alone.
2. Create a new agent of the kind that coordinates a team. Name it Mira.
3. Paste [`instructions.md`](instructions.md) as the coordinator's instructions, unchanged.
4. Attach the thirteen published specialists. Give each the short description that the team list in the instructions gives it.
5. Give Mira no tool, no knowledge source, no skills and no memory.
6. Publish, and run the nineteen tests of [`tests.yaml`](tests.yaml), each five times. Run them on the published team: a team that is still a first draft does not call its specialists, so it answers every request alone.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write up research request RRS-7502.": reaches Market Research Summary. Two notes give 41% and 52% for the same share; both are given.
- "Write the piece for brief CBF-7802.": reaches Content Drafting. The product sheet is written without the expired claim MCL-7206 and saved as a draft.
- "Check this for a trade press advertisement: Our elbows are fitted 30% faster than Ostrell Fittings' elbows.": reaches Claim Check. Two points to correct.
- "Summarise the results of campaign CMP-7902.": reaches Campaign Results Summary. Spend is USD 3,500.00 over the budget; the summary is saved as a draft.
- "Set out our wins and losses by product.": reaches Win and Loss Summary. 21 closed deals, 16 won and 5 lost.
- "What is on the editorial calendar?": reaches Editorial Calendar Check. 16 slots, six of them open.
- "How many enquiries came from the email newsletter in September 2026?": reaches Audience Analyst. 84, from web analytics.
- "Count a cohort for brief CBF-7801: installers and plumbers in Northgate who are interested in press-fit fittings and subscribe to the newsletter.": reaches Audience Cohort Builder. 148 profiles, saved as a draft for the brief.
- "Which sections of the website are rising and which are falling?": reaches Content Trends. Press-fit fittings is rising and valves is falling.
- "Give me the profile of account ACC-1253.": reaches Account Profile. One company, joined across the sources.
- "Plan our social posts for January, three a week.": the team has no specialist for that yet.
- "I need help with the press-fit elbow blog post.": Mira asks whether a piece is to be written from a brief or a text already written is to be checked.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Every stop of the thirteen specialists holds through Mira: a person edits and publishes a piece, the person who asked decides on a research report, a claim's approver decides on a claim, the marketing manager decides where a budget goes, and a person decides what is done with a cohort. Where the team has no specialist for a job, a person does the job.
