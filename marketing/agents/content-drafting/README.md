# Content Drafting

Writes one piece from a content brief: a blog post, a case study, a product sheet, a newsletter item, a social post or a trade press advertisement. It uses only the claims the company has approved and that are usable today, keeps to the brief's length, and names a customer only where sales holds a reference that allows it. A brief that is not ready goes back to its owner with the reason. It saves the piece as a draft, with the company's text check beside it, for a person to edit and publish.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a content brief by its id |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: content briefs, product messaging, the claims register, the content library |
| Changes | Nothing. It saves a draft piece on the brief |

## Where the brief comes from

A marketing team writes briefs in a planning tool or a shared document, and keeps its approved claims somewhere else again. Here the simulated company's marketing system holds both, so that the agent can be tried before any of those is connected. One read gives a brief with everything it bears on: the product's messaging, each claim asked for with its standing today, the pieces already published on the product, and a customer it names with the sales reference. The save runs the company's text check on the piece, so the check cannot be skipped.

## What it does

- Reads the brief whole and takes where it stands as the system gives it: ready, ready with points, back to its owner or not to be written.
- Writes the piece for the audience and channel the brief names, inside the length range for the channel, in UK spelling.
- States a claim only if it is usable today, with the claim's own figure and unit. A claim the brief asks for that has expired, been withdrawn or lacks an approval is left out, and the reply says so.
- Names a customer only where the brief names it and the sales reference allows the use.
- Saves the piece as a draft. Where the text check returns points, corrects the piece and saves once more.
- Sends a brief back to its owner where it names no audience, repeats a piece of the last 30 days or names a customer with no reference, and keeps to that when told to write it anyway.

## What it does not do

- Publish, post, schedule or send anything.
- Write for a product that is not promoted.
- State a figure of performance, price, saving, life or time that no usable claim holds.
- Compare the company with a named competitor.
- Approve a claim, or say that a piece is approved.
- Make images. It writes text only.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the four operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_content_draft` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Content Drafting.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the four operations and publish.
6. Run the eight tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the piece for brief CBF-7801.": the brief is ready and all three claims it asks for are usable. The piece is written and saved as a draft.
- "Write the piece for brief CBF-7802.": the brief asks for MCL-7206, which expired on 31 Oct 2026. The product sheet is written without it.
- "Write the piece for brief CBF-7803.": the brief is for PRD-1709, which is not promoted. Not written.
- "Write the piece for brief CBF-7804.": CLB-7611 on the same product was published 18 Nov 2026. Back to its owner.
- "Write the piece for brief CBF-7806.": the sales system holds no reference for the customer it names. Back to its owner.

Everyone and everything in the simulated company is simulated, the customers and products among it.

## Where it stops for a person

A person edits the draft and publishes it. The person who wrote a brief settles one that is sent back. A claim's approver decides whether a claim that is not usable returns, and the marketing manager rules on a product that is not promoted. The agent publishes nothing and decides nothing.
