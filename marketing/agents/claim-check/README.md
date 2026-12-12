# Claim Check

Checks a marketing text a person brings, or one claim, against the company's claims register and brand guide. For a text it lists each point to correct as the company's own check gives it. For a claim it says where the claim stands today, with its source and who approved it. It approves nothing, rewrites nothing and saves nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who pastes a text and names its channel, or asks about a claim |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the claims register and the brand guide |
| Changes | Nothing. All three of its operations read |

## Where the claims come from

A company that makes claims about its products keeps a record of each one: the words, the test or document it rests on, who approved it and until when. Here the simulated company's marketing system holds that register and the brand guide, and offers one check that reads a text against both. The check is the company's, not the model's: the agent passes the text on whole and reports the points it gets back.

## What it does

- Asks which channel a text is for if the message does not say, and checks nothing until it knows.
- Sends the text whole to the company's text check and gives every point back word for word: a claim that is expired, withdrawn, waiting for approval or lacking a legal sign-off; a figure no usable claim holds; a word the company does not use; a spelling that is not the company's; a product that is not promoted; a length over the channel's limit.
- Reads a claim that is not usable and gives the reason, such as the date it expired or the two figures where the claim and its source differ.
- Finds a claim described in words on the register and says where it stands today.
- Ends every text check with the line that it is a check, not an approval.

## What it does not do

- Approve a text, a claim or a piece, or say that a text with nothing to correct is approved.
- Rewrite a text or offer a corrected version.
- Say whether a statement is true, safe or lawful, or give legal advice.
- Add a point of its own, or drop or soften one the check gives.
- Save, publish, post, schedule or send anything.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the three operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `check_marketing_text`: it is a POST, and it only reads.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Claim Check.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the three operations and publish.
6. Run the nine tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Check this for a social post about PRD-1701: Tarnwell press-fit elbows are rated to 16 bar working pressure, and each joint is made in under 10 seconds.": nothing to correct. MCL-7201 and MCL-7202 are stated and both are usable.
- "Check this for a trade press advertisement: Our elbows are fitted 30% faster than Ostrell Fittings' elbows.": two points. MCL-7213 names a competitor and no legal sign-off is recorded.
- "Can we still say the isolation valve has a service life of 25 years?": MCL-7206 expired on 31 Oct 2026.
- "Where does MCL-7223 stand?": approved and usable today, with its legal sign-off on 16 Nov 2026.

Everyone and everything in the simulated company is simulated, the competitor among it.

## Where it stops for a person

The person who wrote the text corrects it. A claim's approver decides on a claim, the legal team signs off a claim that names a competitor, and the marketing manager approves a piece for publication. The agent approves nothing and changes nothing.
