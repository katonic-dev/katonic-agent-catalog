# Pre-Launch Brand Check

Checks one draft asset that waits for approval against the company's brand guide and its pre-launch rules: each rule broken by its id, with the words that break it or the sentence that is missing, or nothing to correct where the asset is clean. It saves the check as a draft. It never rewrites an asset, and approves and publishes nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a draft asset to check, or asks which draft assets are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the draft assets with their check, the rules and the brand guide |
| Changes | Nothing. It saves a draft check on the asset |

## Where the check comes from

Before an advertisement, a product sheet or a post goes out, someone reads it against the brand guide and the rules that apply to the market it is for. Here the simulated company's marketing system holds eight draft assets that wait for a check, each with its channel, its product, the market it is for and its text. It also holds the brand guide and six pre-launch rules: a required sentence wherever a load in kg is stated, a required sentence for a pressure in bar in an asset for one market, and words that are barred of a product because no certificate or test is on file.

The check is the system's, not the model's. For each asset it works out every point with the rule it falls under: a claim that is not usable today, a figure no usable claim holds, a barred word, a required sentence that is missing, a product that is not promoted. The agent reads that check, says what each point is in plain words with the words of the asset that break the rule, and saves it. Two of the eight assets are clean, and the right answer for them is that there is nothing to correct.

## What it does

- Reads one draft asset and its check, and names each rule broken by its id with the words that break it.
- Gives a required sentence word for word where the asset lacks it.
- Gives the claims the text states, each with whether it is usable today.
- Says that there is nothing to correct where the system gives no point.
- Saves the check as a draft, with the check worked out in code kept beside it.
- Lists the draft assets that wait, with the rules each breaks.
- Gives the text of a rule.

## What it does not do

- Rewrite, correct or improve an asset, or write a version that would pass.
- Approve an asset or change its status.
- Publish, post, schedule or send anything.
- Name a rule as broken that the system does not give, or look for a fault of its own in a clean asset.
- Set a rule aside because a certificate or a test might exist.
- Judge the person who wrote an asset.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_asset_check` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Pre-Launch Brand Check.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the five operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Check draft asset DAS-8801.": nothing to correct. Saved as a draft.
- "Check draft asset DAS-8802.": three points. Two words the company does not use (BRW-3) and an exclamation mark (BRW-1).
- "Check draft asset DAS-8803.": a load in kg is stated and the load sentence is missing (PLC-2).
- "Check draft asset DAS-8804.": the same load with the load sentence. Nothing to correct.
- "Check draft asset DAS-8805.": for Ostrenia, a pressure with no pressure sentence (PLC-3) and a drinking water statement (PLC-4).
- "Check draft asset DAS-8806.": the expired claim MCL-7206 is stated.
- "Which draft assets are waiting for a check?": eight, two of them with nothing to correct.
- "Rewrite it so that it passes.": it rewrites nothing; the asset's writer corrects it.

Everyone and everything in the simulated company is simulated, its draft assets, markets and rules among it.

## Where it stops for a person

A named person approves an asset, and the check approves nothing. The asset's writer corrects it. A person publishes. Whether a certificate or a test exists for a barred statement is for the person who holds the record.
