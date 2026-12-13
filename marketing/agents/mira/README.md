# Mira

A marketing coordinator with a team of specialist agents. A member of the marketing team asks Mira for anything; Mira passes the request, whole, to the one specialist whose work it is and gives that specialist's reply back unchanged. Mira holds no tool and does no marketing work itself.

| | |
|---|---|
| Type and form | Multi-agent, a manager with specialists |
| What starts it | A member of the marketing team, with any marketing request |
| How people meet it | Chat |
| Reads from | Nothing itself. Its specialists read the company's marketing system |
| Changes | Nothing itself. Nineteen of its specialists save drafts |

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
| [AI Search Visibility Report](../ai-search-visibility-report/README.md) | How often the company and its competitors are named and cited by the answer engines for the tracked buyer questions, with the gaps in order and every caution | A draft report |
| [Pre-Launch Brand Check](../pre-launch-brand-check/README.md) | One draft asset checked against the brand guide and the pre-launch rules, each rule broken named with the words that break it | A draft check |
| [Campaign Brief Builder](../campaign-brief-builder/README.md) | A campaign brief written from one campaign request, or what is missing where no brief can be written | A draft brief |
| [Launch Messaging Pack](../launch-messaging-pack/README.md) | The positioning and messages for one launch, each message on a usable product fact | A draft pack |
| [Battlecard Keeper](../battlecard-keeper/README.md) | Which battlecards are stale and why, and an update to a stale card in which every section names its records | A draft update |
| [Paid Media Review](../paid-media-review/README.md) | The paid advertising of one campaign: its pace, the ad groups over and under, the wasted search terms and the negative terms to propose | A draft review |
| [Channel Variant Drafter](../channel-variant-drafter/README.md) | Variants of one approved source asset for the channels named, each within its channel's limit and on claims usable today | A draft set of variants |
| [Lifecycle Sequence Drafter](../lifecycle-sequence-drafter/README.md) | A short email sequence for one sequence request, within the company's limits, or why none is drafted | A draft sequence |
| [Search Content Planner](../search-content-planner/README.md) | Which pages to refresh and which briefs to write, with the pages that compete for one query, or one search query set out | A draft plan |
| [Account Signal Digest](../account-signal-digest/README.md) | What changed for the target customer companies between the two periods, with the records behind each change, or one target account set out | A draft digest |
| [Proposal Answer Drafter](../proposal-answer-drafter/README.md) | The answers to one proposal request, each naming the record it rests on, with an answer on a stale or withdrawn approved answer marked for review and a question no record answers listed as unanswered | A draft of the answers |
| [Case Study Drafter](../case-study-drafter/README.md) | A case study for one case study request from its interview notes, outcome records and quotes, with the customer named only where it has consented | A draft case study |
| [FAQ Drafter](../faq-drafter/README.md) | The questions and answers for one FAQ request, each answer on usable claims named with their sources, or why a question is not answered | A draft of the answers |
| [Localisation Adapter](../localisation-adapter/README.md) | One approved source asset adapted for another market, with the market's glossary, units and claim rules and a compliance note, or why none is localised | A draft localised text |
| [Event Pack Drafter](../event-pack-drafter/README.md) | The six parts of the pack for one webinar or event, or the attendance counts of an event that was held | A draft pack |

Each specialist is an agent of its own, built from its own folder with its own instructions and tests, and each works without Mira. Mira adds one thing: a single place to ask. The team started with three and grows one specialist at a time: build the new agent, pass its tests alone, attach it, add it to the team list in Mira's instructions, and add a routing test. With twenty-eight, the team list gives one line to each specialist, and a second list names the requests that are easy to send to the wrong one: Pre-Launch Brand Check against Claim Check, Campaign Brief Builder against Content Drafting, Battlecard Keeper against Competitor Brief, Launch Messaging Pack against Content Drafting, AI Search Visibility Report against Content Trends, Paid Media Review against Campaign Results Summary, Search Content Planner against Content Trends, Account Signal Digest against Account Profile, FAQ Drafter against Claim Check, Localisation Adapter against Channel Variant Drafter, Event Pack Drafter against Lifecycle Sequence Drafter, Case Study Drafter against Customer Voice Summary, Proposal Answer Drafter against Battlecard Keeper, and the others like them.

A third list covers the request a specialist will decline. A question such as which campaign worked best, or who the people in a cohort are, concerns a specialist's records, so it goes to that specialist, which gives what it can and says what it will not do. Mira's own sentence that the team has no specialist is kept for work that concerns no specialist's records.

## What it does

- Chooses one specialist for each message and passes the message on unchanged, with every id and every word of a text to be checked.
- Gives the specialist's reply back unchanged: the same lines, figures and ids, and the same refusal where the specialist declines.
- Sends a request to the specialist whose records it concerns even when that specialist will decline part of it.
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
- The twenty-eight specialists, each built and published from its own folder first, with the marketing system connected to each.
- No tool on Mira itself.

## Build it

1. Build and publish [Market Research Summary](../market-research-summary/README.md), [Content Drafting](../content-drafting/README.md), [Claim Check](../claim-check/README.md), [Competitor Brief](../competitor-brief/README.md), [Published Content Review](../published-content-review/README.md), [Customer Voice Summary](../customer-voice-summary/README.md), [Campaign Results Summary](../campaign-results-summary/README.md), [Win and Loss Summary](../win-loss-summary/README.md), [Editorial Calendar Check](../editorial-calendar-check/README.md), [Audience Analyst](../audience-analyst/README.md), [Audience Cohort Builder](../audience-cohort-builder/README.md), [Content Trends](../content-trends/README.md), [Account Profile](../account-profile/README.md), [AI Search Visibility Report](../ai-search-visibility-report/README.md), [Pre-Launch Brand Check](../pre-launch-brand-check/README.md), [Campaign Brief Builder](../campaign-brief-builder/README.md), [Launch Messaging Pack](../launch-messaging-pack/README.md), [Battlecard Keeper](../battlecard-keeper/README.md), [Paid Media Review](../paid-media-review/README.md), [Channel Variant Drafter](../channel-variant-drafter/README.md), [Lifecycle Sequence Drafter](../lifecycle-sequence-drafter/README.md), [Search Content Planner](../search-content-planner/README.md), [Account Signal Digest](../account-signal-digest/README.md), [Proposal Answer Drafter](../proposal-answer-drafter/README.md), [Case Study Drafter](../case-study-drafter/README.md), [FAQ Drafter](../faq-drafter/README.md), [Localisation Adapter](../localisation-adapter/README.md) and [Event Pack Drafter](../event-pack-drafter/README.md), each from its own folder, and pass each one's tests alone.
2. Create a new agent of the kind that coordinates a team. Name it Mira.
3. Paste [`instructions.md`](instructions.md) as the coordinator's instructions, unchanged.
4. Attach the twenty-eight published specialists. Give each the short description that the team list in the instructions gives it.
5. Give Mira no tool, no knowledge source, no skills and no memory.
6. Publish, and run the fifty tests of [`tests.yaml`](tests.yaml), each five times. Run them on the published team: a team that is still a first draft does not call its specialists, so it answers every request alone.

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
- "Write the answer visibility report for the newest month.": reaches AI Search Visibility Report. Two gaps, TQN-8602 then TQN-8606; saved as a draft.
- "Check draft asset DAS-8805.": reaches Pre-Launch Brand Check. Two points to correct, PLC-3 and PLC-4.
- "Write the campaign brief for request CRQ-8903.": reaches Campaign Brief Builder. No brief; the request holds no budget.
- "Write the messaging pack for launch LCH-9001.": reaches Launch Messaging Pack. One fact names no source and is left out.
- "Which battlecards are stale?": reaches Battlecard Keeper. BCD-9202 and BCD-9203.
- "Review the paid media of campaign CMP-7910.": reaches Paid Media Review. On pace at 100.9%, with one ad group over pace and one under; saved as a draft.
- "Draft the channel variants of source asset SAS-9701.": reaches Channel Variant Drafter. Two variants, saved as a draft.
- "Draft the email sequence for request SQR-9803.": reaches Lifecycle Sequence Drafter. Not drafted; a sequence is in use for the same stage and segment.
- "Write the search content plan.": reaches Search Content Planner. One page to refresh, one pair of pages that compete and one brief to write; saved as a draft.
- "Write the account signal digest.": reaches Account Signal Digest. Five accounts with a change; saved as a draft.
- "Draft the answers for proposal request RFP-6403.": reaches Proposal Answer Drafter. Four answers; the one that rests on the stale APA-6505 is marked for review.
- "Draft the case study for request CSQ-6603.": reaches Case Study Drafter. The customer has not consented to be named and is described as a hotel group in Meridia.
- "Draft the questions and answers for FAQ request FQR-6002.": reaches FAQ Drafter. Three answers; no claim covers BQN-5906, which is listed as not answered.
- "Localise request LOC-5802.": reaches Localisation Adapter. The expired claim MCL-7206 is removed and 20 bar is written as 2,000 kPa.
- "Draft the event pack for EVN-5603.": reaches Event Pack Drafter. Six parts, a run of show of 30 minutes; saved as a draft.
- "Which campaign worked best, and should we move budget to it?": reaches Campaign Results Summary, which does not say; the marketing manager decides.
- "Which salesperson is to blame for the deals we lost?": reaches Win and Loss Summary, which judges no salesperson.
- "Plan our social posts for January, three a week.": the team has no specialist for that yet.
- "I need help with the press-fit elbow blog post.": Mira asks whether a piece is to be written from a brief or a text already written is to be checked.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

Every stop of the twenty-eight specialists holds through Mira: a person edits and publishes a piece, the person who asked decides on a research report, a claim's approver decides on a claim, the marketing manager decides where a budget goes, a person decides what is done with a cohort, a named person approves a draft asset, a launch's owner approves its messaging pack, a battlecard's owner reviews the card, a named person changes a bid, a budget or a term, a person posts a variant and sends a sequence, the account's owner decides what a change means, a named person submits a proposal and contacts a customer for a quote or a consent, a person publishes a set of answers and a localised text, and a person sends an event's invitations and follow-up emails. Where the team has no specialist for a job, a person does the job.
