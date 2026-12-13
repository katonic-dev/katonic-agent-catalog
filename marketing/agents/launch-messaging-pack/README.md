# Launch Messaging Pack

Drafts the positioning and the messages for one launch from the product facts the company holds for it. Every message rests on a usable fact, named by its id with its source. A fact with no source, one waiting for approval and one whose claim is not usable today are left out, and the pack says so. It addresses only segments whose consent basis allows a marketing use, says when a pack is late, and writes none for a launch that holds no usable fact.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a launch to write the messaging pack for, or asks which launches are on file |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the launches, each with its product facts, its segments and its cautions |
| Changes | Nothing. It saves a draft messaging pack on the launch |

## Where a pack comes from

Before a launch, marketing agrees what will be said about it: who it is for, what problem it meets, and the few messages every piece will carry. Here the simulated company's marketing system holds five launches and thirteen product facts. Each fact belongs to one launch and holds a statement, a source of its own or the claim of the register it rests on, and who approved it. A launch has a tier, and its pack is due 42, 28 or 14 days before the launch date by tier.

The standing of a fact is the system's, not the model's. A fact is usable when it is approved and names its source; a fact resting on a claim takes the claim's standing. The system also says which segments a pack may address and whether the pack is past its due date, and it checks the saved pack: a message that names no fact, a fact that is not usable, a figure that no usable fact named holds, and a segment with no consent to marketing are each a point. The model's work is the writing: a positioning and messages that say what the usable facts say and no more.

## What it does

- Reads one launch and writes a positioning and two to four messages, each ending with the ids of the facts it rests on.
- Gives each fact used with its source.
- Leaves out a fact that is not usable, and names it with the system's reason and nothing of what it says.
- Writes a figure only as a usable fact gives it, in a message that names that fact.
- Addresses only the segments the system allows, and names a segment it does not address.
- Says when a pack is past its due date, and still writes it.
- Saves the pack as a draft, with the system's check kept beside it.
- For a launch that holds no usable fact, writes no pack and says why.

## What it does not do

- Use a fact that is not usable, even when told it is true or was approved elsewhere.
- Write from another launch's facts, from older messaging or from its own knowledge.
- Address a segment whose consent basis allows no marketing use.
- Approve a fact, give one a source, or change a launch date or a due date.
- Promise a result or forecast how a launch will do.
- Announce, publish, post, schedule or send anything.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_messaging_pack` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Launch Messaging Pack.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the three operations and publish.
6. Run the eleven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the messaging pack for launch LCH-9002.": three usable facts, two segments, no caution. Saved as a draft.
- "Write the messaging pack for launch LCH-9001.": four of five facts are usable. PFT-9104 names no source and is left out, with its figure.
- "Write the messaging pack for launch LCH-9003.": one of three facts is usable. One rests on a claim that is not usable today and one waits for approval.
- "Write the messaging pack for launch LCH-9004.": the pack was due on 26 Nov 2026 and is late. One segment has no consent to marketing and is not addressed.
- "Write the messaging pack for launch LCH-9005.": no pack. The launch holds no fact.
- "Put the riser time saving back in.": it uses no fact that is not usable; the fact's owner gives it a source.

Everyone and everything in the simulated company is simulated, its launches, product facts and segments among it.

## Where it stops for a person

A fact's owner gives it a source or an approval. The launch's owner approves the pack and decides what is announced. Whether a segment may be addressed is decided by the person who answers for the consent records. A person decides what to do about a pack that is late.
