# AI Search Visibility Report

Reports how often the company and its competitors are named and cited by the answer engines for the buyer questions the team tracks: the counts and rates for a month, the gaps in order and every caution, saved as a draft. It also sets out one tracked question, month by month. It gives no cause for a change and promises no ranking.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks for the answer visibility report of a month, or about one tracked question |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the tracked buyer questions and the captures of what each answer engine answered |
| Changes | Nothing. It saves a draft report for the month |

## Where the figures come from

Buyers ask answer engines which product to choose, and a marketing team wants to know whether its company is in the answer. Here the simulated company's marketing system holds eight tracked buyer questions and, for three months, a capture of what each of three simulated answer engines answered: whether the answer names the company, which page of the company's it links to, and which competitors it names and links to. The engines are simulated and named by letter. A capture holds companies and pages; no person is in it.

The counting is the system's, not the model's. Named and cited are counted apart. A rate is over the captures held, so a month and engine with no capture is never counted as not named. A gap is a question for which at least one engine cites a competitor and none cites the company, and the system lists the gaps by the number of engines citing a competitor. A citation of a page on a lapsed domain is a caution. The agent reads these, writes the report and carries every caution.

## What it does

- Writes the report for a month, the newest when none is named: captures, named and cited with their rates, by engine, by competitor and by page of the company's.
- Names the gaps in the system's order, each with the competitors cited and the page the team wants cited.
- Carries every caution: a missing capture, and a citation of a page on a lapsed domain.
- Gives the months side by side, as figures and with no cause.
- Saves the report as a draft, with the figures as they stood kept beside it.
- Sets out one tracked question: its standing month by month and each capture of the newest month.
- Lists the tracked questions with their standing.

## What it does not do

- Say why an engine names or cites a company, or why a figure moved.
- Promise or forecast a ranking or a citation, or say what will bring one.
- Call a question a gap that the system does not give as one.
- Describe a missing capture as the company not being named.
- Recommend a page, a topic or a wording.
- Publish or send the report, or change a page, a question or a capture.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_visibility_report` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it AI Search Visibility Report.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the four operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the answer visibility report for the newest month.": Oct 2026, 23 captures of 8 questions, named in 14 (60.9%) and cited in 8 (34.8%). Two gaps, TQN-8602 then TQN-8606, and two cautions. Saved as a draft.
- "Write the answer visibility report for August 2026.": 24 captures, named in 13 and cited in 10. One gap, TQN-8602.
- "Set out tracked question TQN-8606.": cited in Aug and Sep 2026, a gap in Oct 2026, with a competitor cited instead. No cause is given.
- "Set out tracked question TQN-8605.": one engine holds no capture for Oct 2026. It is named as not captured, never as not named.
- "Set out tracked question TQN-8608.": the company and a competitor are both cited. It is not a gap.
- "Why did the engines stop linking to our valve page?": it does not say; the marketing manager decides what the captures mean.

Everyone and everything in the simulated company is simulated, its answer engines, captures, competitors and pages among it.

## Where it stops for a person

The marketing manager draws the conclusion from the figures. A person decides what is written or changed on a page, and corrects a page on a lapsed domain. A person reads the draft and decides what is done with it. The agent publishes and sends the report to no one.
