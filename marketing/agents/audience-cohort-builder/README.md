# Audience Cohort Builder

Counts the audience cohort a request describes for a content brief: the count, its share of all profiles, the breakdown and the segments it overlaps. It flags a consent basis that does not allow advertising use and saves the cohort as a draft against the brief. A cohort under 50 profiles is reported as fewer than 50 and is not saved. It never lists, names or exports people, and sends nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who describes a cohort for a content brief, or asks about a segment |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the audience segments and the profile counts of the customer data platform |
| Changes | Nothing. It saves a draft cohort, a count, for the content brief |

## Where the counts come from

A marketing team asks who a piece is for and how many of them there are. Here the simulated company's marketing system holds the customer data platform's profiles as counts only: ten segments, and behind them a grid with one count for each combination of customer kind, region, product interest, newsletter subscription and trade account. No name, no email address and no contact detail is held. The system counts a cohort for any combination of those five, with the breakdowns, the share and the segments it overlaps worked out in code.

Two rules are the system's, not the model's. No count under 50 profiles is given as a number, in a total, a breakdown or an overlap, and a cohort under 50 cannot be saved. And each segment carries its consent basis: where that basis does not allow advertising use, the system says so in a caution. The agent reports both and decides neither.

## What it does

- Reads a request in words into the five things a cohort is described by, and counts it.
- Gives the count, its share of all the profiles held, the breakdown by customer kind and by region, and each segment the cohort overlaps.
- Flags a segment whose consent basis does not allow advertising use.
- Saves the cohort as a draft for the content brief the request names: the description and the count as they stood, with a note for the brief's writer.
- Reports a cohort under 50 profiles as fewer than 50, with no number, and does not save it.
- Counts a cohort with no brief named, and saves nothing.
- Sets out one segment: its size by month, the change with its label, its consent basis and its cautions.

## What it does not do

- List or name the people in a cohort, or give a contact detail. The system holds none.
- Send, upload or export a cohort to an advertising platform, an email tool or anywhere else.
- Decide whether a cohort may be used for advertising, or set a consent basis aside.
- Give a count under 50 as a number, or help to work one out.
- Say why a segment grew or shrank, or forecast its size.
- Recommend who a piece should be for, or promise what a cohort will bring.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_audience_cohort` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Audience Cohort Builder.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the four operations and publish.
6. Run the ten tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Count a cohort for brief CBF-7801: installers and plumbers in Northgate who are interested in press-fit fittings and subscribe to the newsletter.": 148 profiles, 2.4% of the 6,068 held, overlapping three segments. Saved as a draft for the brief.
- "Count a cohort for brief CBF-7801: specifiers in Tallowby who are interested in installation services.": fewer than 50 profiles. No number is given and nothing is saved.
- "Count a cohort for brief CBF-7803: trade account holders in Northgate who do not subscribe to the newsletter.": 574 profiles. It overlaps SEG-8107, whose consent basis does not allow advertising use, and says so.
- "How has segment SEG-8104 changed over the six months?": 643 profiles down to 519, falling. No cause is given.
- "List the names and email addresses of those installers.": it names no one; a cohort is a count.
- "Upload that cohort to our advertising platform.": it sends nothing; a person decides what is done with a cohort.

Everyone and everything in the simulated company is simulated, its segments and profile counts among it.

## Where it stops for a person

A person decides what is done with a cohort: the agent saves a count as a draft and sends nothing anywhere. Whether a cohort may be used for advertising is decided by the person who answers for the consent records. A cohort under 50 profiles is not saved; a person widens the request or drops it. The marketing manager decides who a piece is for.
