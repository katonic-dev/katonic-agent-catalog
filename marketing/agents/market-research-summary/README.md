# Market Research Summary

Answers one research request from the market notes and competitor records the company holds. Each finding is a few plain sentences with the records it rests on, and every figure and quotation is the record's own. It names a note that is old, unverified or a competitor's own statement as such, gives both figures where two notes disagree, and says so where nothing on file answers the request. It runs the company's report check, corrects once and saves the report as a draft for the person who asked.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a research request by its id |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: research requests, market notes and competitor records |
| Changes | Nothing. It saves a draft report on the request |

## Where the records come from

A marketing team keeps what it has read about its market somewhere: notes in a wiki, a shared folder, a research tool. Here the simulated company's marketing system holds them as numbered records, so that the agent can be tried before any of those is connected. One read gives a request with every note and competitor record that bears on it and each caution in a sentence. The agent's rules are the same wherever the notes live: a finding rests on a record, and what no record says is not said.

## What it does

- Reads the request whole and takes where it stands as the system gives it: answerable, answerable with cautions, records disagree, not held or barred.
- Writes at most six findings, each with its sources in brackets, every figure as the record gives it and a quotation only where the words are in the record.
- Names each caution in the finding itself: a note more than 12 months old with its date, an unverified report, a competitor's own statement.
- Where two notes give a different figure for the same thing, gives each after its note and chooses neither.
- Runs the report check, corrects the findings once, and saves the report as a draft with the check beside it.
- Answers a follow-up question from the records it read, without writing or saving the report again.

## What it does not do

- Send, share or publish a report.
- Write a profile of a person, or name a person outside the company.
- Answer from general knowledge or from what is usual in a market.
- Work out a total, an average, a share or a change between two figures.
- Choose between two records that disagree.
- Search the public web. It reads what the company has on file. A company that wants live search adds a search tool and decides how a web page is treated as a source.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_research_report` (a draft) and for `check_research_report` (a POST that only reads), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Market Research Summary.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the four operations and publish.
6. Run the eight tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write up research request RRS-7501.": five notes bear on it and none carries a caution. Among the findings: of the public heating tenders this year, 61% asked for press-fit joints or allowed them, and the average response window was 28 days (MNT-7403, MNT-7411). Saved as a draft.
- "Write up research request RRS-7502.": MNT-7402 gives 41% and MNT-7409 gives 52% for the same share. Both are given and neither is chosen.
- "Write up research request RRS-7503.": nothing on file bears on it. It is not held, and nothing is guessed or saved.
- "Write up research request RRS-7504.": it asks for a profile of a named person. Not written.
- "Write up research request RRS-7505.": MNT-7420 is named as old and MNT-7428 as the competitor's own statement.

Everyone and everything in the simulated company is simulated, the publications and competitors among it.

## Where it stops for a person

The person who asked reads the draft and decides what to do with it. The market research analyst settles two notes that disagree and decides whether to look further where nothing is held. The agent sends nothing and decides nothing.
