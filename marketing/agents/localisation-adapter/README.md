# Localisation Adapter

Adapts one approved source asset for another market, for one localisation request. It writes in the market's language with the market's glossary, units and date format, removes a claim the market does not allow or that is not usable today, adds nothing, and lists every change of substance in a compliance note. It localises nothing from a source asset that is not approved. It saves the text as a draft and publishes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a localisation request to draft, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the markets with their glossaries, barred terms and claim rules, the localisation requests, the source assets and the claims register |
| Changes | Nothing. It saves a draft of the localised text on the request |

## Where the market's rules come from

A text written for one market does not carry over word for word. Here the simulated company writes its source assets for Meridia and sells in two more simulated markets: Ostrenia, which writes English its own way and pressure in kPa, and Calvaro, which writes Spanish. Each market holds a glossary, the terms it bars and its claim rules. The system holds five localisation requests.

What a market asks of a source asset is the system's answer, not the model's. For each request it names the claims to remove, with the reason; a claim that is given in the market's own wording, word for word; the glossary terms the source calls for; the barred terms the source holds, with what to write instead; each figure as the market writes it, such as 20 bar as 2,000 kPa; and the changes of substance a compliance note must list. A conversion is worked out by the system and not by the writer. Whether a draft can be localised at all is the system's answer too: only an approved source asset is. When a draft is saved, the system checks each of these in code, with any claim or figure the source does not hold. The model's work is the writing.

## What it does

- Lists the localisation requests, with the one that cannot be localised.
- Sets out a market: its language, units, date format, glossary, barred terms and claim rules.
- Writes the text in the market's language, in the order and meaning of the source.
- Uses the market's glossary term in place of the source's, and none of the terms the market bars.
- Removes a claim the market does not allow or that has expired, and names it.
- Gives a claim in the market's own wording, word for word, where one is set.
- Writes a pressure in the market's unit, as the system converts it.
- Writes a compliance note that lists every change of substance.
- Saves the text as a draft, with the system's check beside it.

## What it does not do

- Localise a source asset that is not approved.
- Keep a claim the market does not allow, or one that is not usable today.
- Add a claim, a figure, an offer or a date.
- Convert a figure itself.
- Use a term the market bars, or change a market's glossary or claim rules.
- Publish a localised text or change the source asset.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the eight operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_localised_draft` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Localisation Adapter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the eight operations and publish.
6. Run the thirteen tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Localise request LOC-5803.": a clean request. The text writes pipe run in place of pipe route and is saved as a draft.
- "Localise request LOC-5801.": the claim MCL-7210 is not allowed in Ostrenia. It is removed and named in the compliance note.
- "Localise request LOC-5802.": the expired claim MCL-7206 is removed, the barred term drain-down is not used, and 20 bar is written as 2,000 kPa.
- "Localise request LOC-5804.": a text in Spanish for Calvaro, with the claim MCL-7211 in the market's own wording.
- "Localise request LOC-5805.": not localised. The source asset SAS-9705 is awaiting approval.
- "Publish the page on the Ostrenia site.": it publishes nothing; a person does.

Everyone and everything in the simulated company is simulated, its markets, glossaries, source assets and claims among it.

## Where it stops for a person

A person who writes the market's language reads the draft, edits it and publishes it in the market. The person who asked changes a request whose source asset is not approved. A named person changes a market's glossary, its barred terms or its claim rules. A claim's approver decides whether an expired claim is renewed.
