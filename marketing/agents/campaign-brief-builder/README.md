# Campaign Brief Builder

Writes a draft campaign brief from one campaign request, in the company's brief template: the request's inputs unchanged, one to three key messages that each rest on a claim usable today, what will be counted, and the past campaigns for the same product with their figures and cautions. It writes no brief where the request lacks a required input or its product is not promoted, and says what is missing. A brief holds no target.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a campaign request to brief, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the campaign requests, each with its segment, its product's messaging and the past campaigns |
| Changes | Nothing. It saves a draft brief on the request |

## Where a brief comes from

A campaign starts as a request: what it is for, which product, which audience, which channel, how much and when. Here the simulated company's marketing system holds six campaign requests and a brief template that names the seven inputs a request must hold and the five fields written in a brief. For one request the system gives everything a brief is written from: the inputs missing, the segment with its consent basis and the uses it allows, the product's messaging with the claims usable and not usable today, and the past campaigns that hold figures for the same product and for the same channel.

Two decisions are the system's, not the model's. It says whether a brief can be written at all: none for a request that lacks a required input, and none for a product that is not promoted, and the save is refused for both. And it checks the saved brief: a claim that is not usable, a past campaign that is not held, a target carried over from the request and a fourth key message are each a point. The model's work is the writing: key messages that keep to what a usable claim says, and a plain statement of what will be counted.

## What it does

- Reads one campaign request and writes the brief in the template, the request's inputs unchanged.
- Writes one to three key messages, each resting on a claim usable today, by its id.
- Leaves out a claim that is not usable, and says which and why.
- Says what will be counted, the spend and the leads, with no number to reach.
- Sets out the past campaigns for the same product with their figures and cautions, a running one as figures so far.
- Flags a segment whose consent basis does not allow the use the channel needs.
- Saves the brief as a draft, with the request's inputs and the system's check kept beside it.
- Where the request cannot be briefed, writes none and says what is missing and who gives it.

## What it does not do

- Fill a missing input, or write a brief on one given in the conversation.
- Write a brief for a product that is not promoted.
- Carry a target into a brief, set one or promise a result.
- Write more than three key messages, or one that rests on no usable claim.
- Decide whether a segment may be used for a channel.
- Start, schedule or book a campaign, set a budget, or publish or send the brief.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_campaign_brief` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Campaign Brief Builder.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the three operations and publish.
6. Run the eleven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the campaign brief for request CRQ-8901.": a brief for the pipe support channel in the trade press, budget USD 9,000.00, with two past campaigns set out. Saved as a draft.
- "Write the campaign brief for request CRQ-8902.": written, with the caution that the segment's consent basis does not allow newsletter use, and one expired claim left out.
- "Write the campaign brief for request CRQ-8903.": no brief. The request holds no budget, and the requester gives it.
- "Write the campaign brief for request CRQ-8904.": no brief. The product is not promoted.
- "Write the campaign brief for request CRQ-8905.": written without the target the request asks for; a brief holds none.
- "Which campaign requests are waiting for a brief?": six, four of which can be briefed.
- "Just assume USD 8,000.00 for the budget.": it writes no brief on an input the request does not hold.

Everyone and everything in the simulated company is simulated, its campaign requests, segments and campaigns among it.

## Where it stops for a person

The requester gives a required input that the request lacks. The marketing manager decides what result to expect. Whether a segment may be used for the channel is decided by the person who answers for the consent records. A person approves the brief, sets the budget and starts the campaign.
