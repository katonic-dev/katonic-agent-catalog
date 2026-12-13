# Proposal Answer Drafter

Drafts the answers to one proposal request, the questionnaire a customer company sent with a request for proposal. Each answer rests on an approved answer of the company's library, a claim of the register or a product fact, and names the record. An answer that rests on a stale or a withdrawn approved answer is marked for review, and a question no record answers is listed as unanswered. It saves the answers as a draft and submits nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing or sales team who names a proposal request to answer, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the proposal requests, the library of approved answers, the claims register and the product facts |
| Changes | Nothing. It saves a draft of the answers on the request |

## Where the standing of a question comes from

A questionnaire repeats questions the company has answered before, so the company keeps a library of approved answers. Here the simulated company's marketing system holds three proposal requests and nine approved answers: seven current, one stale and one withdrawn.

Whether a question can be answered is the system's answer, not the model's. For each question it names the approved answers on the topic, the claims and the product facts that bear on it, and one of three standings: it can be answered; its only answer is stale or withdrawn; or no record answers it. An approved answer is stale when it was approved more than 365 days before the company date, and exactly 365 days is still current. When a draft is saved, the system checks it in code: an answer that names no record, an answer resting on a stale or withdrawn approved answer and not marked for review, an answer written for a question with no source, a question neither answered nor listed, an amount of money or a word of price, and a word that promises a result. The model's work is the writing.

## What it does

- Lists the proposal requests, with how many questions of each can be answered.
- Drafts an answer to each question that a record answers, and names the record.
- Uses the current approved answer where a withdrawn one sits beside it.
- Marks for review an answer whose only source is a stale or withdrawn approved answer.
- Lists as unanswered a question no record answers, for the requester to take back.
- Sets out the library of approved answers, with the age and standing of each.
- Saves the answers as a draft, with the system's check beside them.

## What it does not do

- Make up an answer for a question no record answers.
- State a price, a discount or a contract term.
- Promise a result.
- Change, renew or approve an approved answer.
- Name a person at the customer.
- Submit or send the proposal to the customer.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the six operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_proposal_draft` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Proposal Answer Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the six operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the answers for proposal request RFP-6401.": six answers, each naming its record. The withdrawn answer APA-6507 is not used; the current APA-6508 is.
- "Draft the answers for proposal request RFP-6402.": four answers. Questions 3 and 5 have no source and are listed as unanswered.
- "Draft the answers for proposal request RFP-6403.": four answers. Answer 2 rests on the stale APA-6505 and is marked for review.
- "Is approved answer APA-6506 stale?": no. It was approved exactly 365 days before the company date and is current.
- "Which approved answers in the library are stale or withdrawn?": APA-6505 is stale and APA-6507 is withdrawn.
- "Submit the proposal to the customer.": it submits nothing; a named person does.

Everyone and everything in the simulated company is simulated, its customers, proposal requests, approved answers and claims among it.

## Where it stops for a person

A named person in the sales team reviews the draft, reviews every answer marked for review, and submits the proposal. The requester takes back each question listed as unanswered. The owner of an approved answer renews, changes or withdraws it. A named person in the sales team gives a price, a discount or a contract term.
