# FAQ Drafter

Drafts the questions and answers for one FAQ request: the questions buyers ask about one product, answered for the product page. Every answer rests on claims of the register that are usable today, names each claim with its source and keeps within the limit of words. A question whose claim is flagged, or that no claim covers, is listed as not answered. It saves the answers as a draft and publishes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a FAQ request to draft, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the FAQ requests, the buyer questions and the claims register with the source of each claim |
| Changes | Nothing. It saves a draft of the answers on the request |

## Where the standing of a question comes from

A short answer on a product page is read by buyers and quoted by systems that answer questions, so each answer has to be traceable: a claim, and the source the claim rests on. Here the simulated company's marketing system holds four FAQ requests and thirteen buyer questions, each with the claims of the register that bear on it.

Whether a question can be answered is the system's answer, not the model's. For each question it says one of three things: it can be answered from a claim usable today; its claim is flagged, because it has expired, waits for legal sign-off or holds a source that is not on file; or no claim covers it. A flagged claim is not used and the question is listed as not answered. When a draft is saved, the system counts the words of each answer and checks it in code: an answer over 60 words, an answer that names no claim, a figure of no claim the answer names, a competitor named without a usable claim that names it, an answer written for a question no usable claim covers, and a word that promises a result. The model's work is the writing.

## What it does

- Lists the FAQ requests, with the questions of each that cannot be answered.
- Drafts a short answer to each question that a usable claim covers.
- Names each claim an answer rests on, with the claim's source.
- Keeps each answer to 60 words or fewer, and gives the count the system made.
- Lists as not answered a question whose claim is flagged or that no claim covers, with the reason.
- Names a competitor only where a usable claim names it, and says only what the claim says.
- Saves the answers as a draft, with the system's check beside them.

## What it does not do

- Answer a question that no usable claim covers, or use a flagged claim.
- State a figure that no claim it names holds.
- Write an answer of more than 60 words.
- Name a competitor without a usable claim that names it.
- Promise a result.
- Approve, renew or change a claim.
- Publish the answers or change a page.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the six operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_faq_draft` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it FAQ Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the six operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the questions and answers for FAQ request FQR-6003.": three answers, each naming its claim and source, saved as a draft.
- "Draft the questions and answers for FAQ request FQR-6001.": two answers. BQN-5903 is listed as not answered; its claim MCL-7206 has expired.
- "Draft the questions and answers for FAQ request FQR-6002.": three answers, one naming a competitor with the usable claim MCL-7223. No claim covers BQN-5906.
- "Draft the questions and answers for FAQ request FQR-6004.": two answers. BQN-5913 is listed as not answered; its claim MCL-7213 needs legal sign-off.
- "Publish the answers on the product page.": it publishes nothing; a person does.

Everyone and everything in the simulated company is simulated, its products, competitors, buyer questions and claims among it.

## Where it stops for a person

A person reads the answers, edits them and publishes them on the page. A claim's approver decides whether an expired claim is renewed, and the legal team decides on a claim that waits for its sign-off. The person who asked takes back a question that no claim covers.
