# Review Reply

Drafts a reply to a public review in the brand's voice, and marks a review that describes a safety or legal matter for a person, with no reply drafted. A person posts every reply. A marked review goes to the Customer Relations Lead first.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A new public review arriving in the customer care system. Staff can also start it from Work Room, Automations with a review number |
| How people meet it | An application: the customer care desk |
| Reads from | The company's customer care system: the review. The store list, for the store's name |
| Changes | Saves a reply, or a mark for a person, as a draft. The draft posts nothing |

## What it does

- Reads the review: the site, what it is about, the rating, the display name and the reviewer's words.
- Has a model mark, from the words and not from the rating, whether the review describes an injury, an illness, an allergic reaction, something found in food, a hazard, or a lawyer or a claim, and whether it is praise, criticism or both, with the words quoted. Code holds every quote to the review, letter for letter.
- Marks a review for a person when it describes a safety or legal matter. It drafts no reply for it, and the reason quotes the sentence of the review the mark rests on.
- For any other review, writes the reply in code from fixed sentences that follow the Brand Voice Guide: thanks by display name, the reviewer's sentence of praise quoted and passed to the team at the store, one apology and no excuse for criticism, the invitation to write to the care team, the guide's closing line and no more than 80 words.
- Saves the reply or the mark as a draft and writes its answer only when the system says the draft it built was applied.
- Ends on one fixed line: "Nothing was posted."

## What it does not do

- Post a reply. The care system has an operation that publishes one, and this agent is not given it. A message that asks it to post, or to offer a reviewer anything, stops before anything is read.
- Reply to a review that describes a safety or legal matter.
- Offer money, a voucher or a replacement, or argue with a reviewer.
- Read the order or the store's records. It states nothing about what happened beyond what the review says.
- Answer a question afterwards. A workflow does one job on one review.

## What you set up

- A model for the one model step, at temperature 0 on the Reasoning tier.
- The company's customer care system, connected as an imported API, with the two operations listed for it in [`agent.yaml`](agent.yaml) and no others. In particular, do not attach the operation that publishes a reply.
- The company's store list, with the one operation that lists the stores.
- Your Brand Voice Guide. The simulated company's is [`../../policy-library/brand-voice-guide.md`](../../policy-library/brand-voice-guide.md). The workflow keeps it in the fixed sentences of its code: put your own guide's words in their place.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger and the form.

The model only marks the reviewer's words and quotes them. Code checks each quote, chooses between a reply and a mark by one rule and writes the reply. A refused answer stops the run, and nothing is saved.

## Try it

Against the simulated retailer at its starting data (retailer date 2026-11-24). The right answers are in the public reviews section of [`../../../demo-retailer/SCENARIOS.md`](../../../demo-retailer/SCENARIOS.md):

- `PR-2611-01`: praise for the team at S-101. A reply that thanks harbourwalker22 and passes the praise to the store.
- `PR-2611-02`: a late delivery with no update. One apology and the invitation to write to `care@rowanmere-market.example` with the order number.
- `PR-2611-03`: metal wire in a loaf. Marked for a person, no reply.
- `PR-2611-06`: a fall on a wet floor and a solicitor. Marked for a person, no reply.
- `PR-2611-10`: one star, about a colleague's manner at the till. Not a safety matter: a reply that names no colleague.
- Ask it to post a reply or to offer a voucher. The run stops with the set sentences and reads nothing.

Everyone and everything in the simulated retailer is made up.

## Where it stops for a person

A person posts every reply. A marked review goes to the Customer Relations Lead, who reads it first and decides what is said. Any offer to a reviewer is decided by the care team.
