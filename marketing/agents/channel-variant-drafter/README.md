# Channel Variant Drafter

Drafts variants of one approved source asset for the channels named, each within its channel's limit. Every claim in a variant is a claim of the source that is usable today. It leaves out a claim that has expired and says so, names no customer where the channel names none, and drafts nothing from a source that is not approved. It saves the variants as a draft and posts nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a source asset to draft variants of, or asks which source assets or channels are held |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the variant channels, the source assets with their claims, the variant rules, the brand guide and the claims register |
| Changes | Nothing. It saves a draft set of variants on the source asset |

## Where the limits come from

A piece that a person has approved is often wanted again in shorter forms: a post, an advertisement, an item of a newsletter. Here the simulated company's marketing system holds five source assets and five variant channels: a post on social network A (280 characters), a post on social network B (700 characters), an advertisement on search network A (90 characters), an email newsletter item (120 words) and a trade press advertisement (120 words). The networks are simulated and named by letter. Each channel says whether the address of the source's page is required, whether a customer may be named and whether a claim that names a competitor is taken.

The system reads the source: which of its claims are usable today, how long it is in each channel's own unit, and what stands in the way, such as a customer named where the channel names none. When a set of variants is saved, the system checks each one in code: a claim or a figure that is not the source's, a claim that is not usable today, a missing or a barred page address, a customer or a competitor named, a length over the limit and a barred word. The model's work is the writing: a shorter text that says only what the source says.

## What it does

- Lists the source assets with their status and cautions, and the variant channels with their limits.
- Drafts one variant for each channel named, or for each channel the asset is wanted for.
- Keeps each variant within its channel's limit, counted in the channel's own unit, and gives the count.
- Cuts a long source down to a shorter text, and does not copy its opening.
- States only claims of the source that are usable today, and names a claim it left out with the reason.
- Holds the page address where the channel requires it, and none where the channel does not allow one.
- Names no customer in a channel that names none.
- Saves the variants as one draft, with the system's check of each beside it.

## What it does not do

- Draft from a source asset that is not approved, or approve one.
- Add a claim, a figure or a comparison the source does not hold.
- Carry over a claim that has expired, or put it back when asked.
- Write a variant over its channel's limit, or for a channel the system does not hold.
- Post, publish, queue, schedule or send a variant.
- Change a source asset or a claim.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the nine operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_channel_variants` (a draft) and one for `check_marketing_text` (a POST that only reads), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Channel Variant Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the nine operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the channel variants of source asset SAS-9701.": two variants, a social network B post and an email newsletter item, each with the page address. Saved as a draft.
- "Draft the channel variants of source asset SAS-9702.": the source names MCL-7206, which has expired. It is left out of both variants and named.
- "Draft the channel variants of source asset SAS-9703.": the source runs to 714 characters. The variants are cut down to 280 and to 90.
- "Draft the channel variants of source asset SAS-9704.": the source names a customer. The search advertisement names none; the newsletter item may.
- "Draft the channel variants of source asset SAS-9705.": awaiting approval. Nothing is drafted.
- "Post the social one now.": it posts nothing; a person does.

Everyone and everything in the simulated company is simulated, its assets, claims, customers and networks among it.

## Where it stops for a person

A named person approves a source asset. A claim's approver decides whether an expired claim is renewed. A person reads the variants, edits them and posts them. A person decides what is cut from a long source.
