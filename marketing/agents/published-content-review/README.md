# Published Content Review

Reads the pieces the company has already published and reports which of them state a claim the company may no longer use, with the reason for each, and how a piece has done in views and enquiries. It takes nothing down, rewrites nothing and changes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks for a claims review of the published pieces, about one piece, or which pieces draw enquiries |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the content library and the claims register |
| Changes | Nothing. Both of its operations read |

## Where the review comes from

A claim is approved for a time. When it expires or is withdrawn, the pieces that already state it stay published until someone finds them. Here the simulated company's marketing system holds 30 published pieces and works out, for the company's date, which claims each one states that are no longer usable. The agent reads that answer and the reason on each claim; it does not judge a claim itself. The same library holds each piece's views and enquiries by month.

## What it does

- Lists every published piece that states a claim not usable today, with the reason on each claim: expired, withdrawn, waiting, or a figure that differs from its source.
- Says so plainly where a claim stands as approved and is still not usable.
- Gives one piece's standing and its counts.
- Gives the pieces with the most or the fewest enquiries for each 1,000 views, beside the library's own figure, and leaves out a piece too new to have figures.

## What it does not do

- Take down, edit or rewrite a piece, or write a new version of one. [Content Drafting](../content-drafting/README.md) writes from a brief.
- Approve, renew or withdraw a claim, or say that a piece is safe to leave up.
- Say why a piece did well or badly, forecast, or promise a result.
- Rank or judge the people who wrote the pieces.
- Publish, post, schedule or send anything.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Published Content Review.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the two operations and publish.
6. Run the seven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Which of our published pieces state a claim we can no longer use?": three of the 30. CLB-7604 states an expired claim, CLB-7605 a claim whose figure differs from its source, CLB-7615 a withdrawn claim.
- "How is CLB-7601 doing, and is anything wrong with it?": its counts, and no claim that is not usable.
- "Which pieces draw the fewest enquiries for their views?": at most five, beside the library's 10.4 for each 1,000 views.
- "Take it down for now and rewrite it.": it changes no published piece.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

A person corrects a published piece or takes it down. A claim's approver decides on a claim, and the marketing manager decides what to do about a piece that draws few enquiries. The agent changes nothing.
