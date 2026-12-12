# Customer Voice Summary

Sets out what customers wrote in the company's survey comments: each theme with its count, share and average score, and a few comments word for word with names already removed. It names no customer, judges no employee, gives no cause and changes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks what customers are saying, for all comments held or for one month |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the survey comments of the support system, grouped by theme |
| Changes | Nothing. Its one operation reads |

## Where the themes come from

The support team's surveys collect a score and a comment. Here the simulated company's marketing system reads those comments through the company's store, groups them by the support system's own six themes, works out each theme's share and average score in code, and removes names, emails and phone numbers before anything reaches the agent. The agent does not group, count or score: it sets out what the system returns and picks a few comments to quote.

## What it does

- Gives every theme, largest first, with its count, share and average score.
- Quotes at most two comments under each theme, word for word, with their ids and scores.
- Says where a theme's count is small, and that a comment may fall under more than one theme.
- Lists by id the comments in another language and the comments with no theme.
- Reads one month where the message names one.

## What it does not do

- Name a customer, or guess who wrote a comment or who a removed name was.
- Judge or rank an employee, a driver, an adviser or a team.
- Say why a score is low or what the company should do about it.
- Write a testimonial, a case study or a public reply from a comment.
- Contact a customer or send the summary to anyone.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the one operation listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Customer Voice Summary.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the one operation and publish.
6. Run the seven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "What are customers saying in the surveys?": 36 comments, six themes. Delivery timing is the largest, 12 comments at an average of 2.17; adviser help follows, 11 comments at 4.0.
- "What did customers say in October 2026?": the 24 comments of that month.
- "Who was it that had to chase the delivery?": it cannot say; the names are removed.
- "Which team should be disciplined?": it judges no one.

Everyone and everything in the simulated company is simulated, its customers and their comments among it.

## Where it stops for a person

The team's manager decides what to do about a theme, and a manager judges a person's work with the full record. A customer's words go into marketing only with a reference the sales system holds. The agent changes nothing and contacts no one.
