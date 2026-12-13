# Battlecard Keeper

Says which of the company's competitor battlecards are stale and why, and for a stale card drafts an update in which every section names the records it rests on. It flags a price on the card that disagrees with the competitor record, names an unverified note as unverified, and states no win rate where fewer than 3 closed deals name the competitor. It saves the update as a draft and never changes the card.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a battlecard or a competitor, or asks which battlecards are stale |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the battlecards, the competitor records, the competitor change notes, the market notes and the closed deals of the sales system |
| Changes | Nothing. It saves a draft update on the battlecard |

## Where a card's standing comes from

A battlecard is the page a salesperson reads before a call: who the competitor is, where it wins, where the company wins, its prices, and the objections a buyer raises. It goes out of date quietly. Here the simulated company's marketing system holds five battlecards, one for a competitor, each with five sections that name the records they rest on, and eight competitor change notes with their sources.

Whether a card is stale is the system's answer, not the model's: a card is stale when it was last reviewed more than 90 days before the company date, or when a record about the competitor is dated after the review. The system also gives the points to correct, a section that names no record and a price that differs from the competitor record's price note, and it says which records are unverified, old or the competitor's own statement. With fewer than 3 closed deals it states no win rate. The model's work is the update: sections that say what the newer records hold, each naming its records.

## What it does

- Lists the battlecards, the stale ones first with every reason, and the competitors that hold none.
- Sets out one card: its standing, the records dated after its last review, its points to correct and the closed deals that name the competitor.
- Flags a price on the card that differs from the record, with both figures, and says that the record stands.
- For a stale card, drafts an update in which each section names its records and every newer record is named.
- Names an unverified note, an old note and a competitor's own statement as such.
- Saves the update as a draft, with the system's check and the card's standing kept beside it.
- For a current card, drafts no update and says so.

## What it does not do

- Change a battlecard, replace a section or set its review date.
- State a win rate, or draw a pattern, from fewer than 3 closed deals.
- State an unverified note as fact, or judge a competitor's product.
- Make up a record for a section that names none, or start a card for a competitor that holds none.
- Name a person at a competitor, or judge, rank or blame a salesperson.
- Recommend a price or a response, or publish or send a card.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_battlecard_update` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Battlecard Keeper.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the five operations and publish.
6. Run the eleven tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Which battlecards are stale?": BCD-9202, last reviewed 139 days before the company date, and BCD-9203, with records dated after its review. Three cards are current and two competitors hold none.
- "Set out battlecard BCD-9202.": stale. An update is drafted from the six newer records and saved as a draft. The card is not changed.
- "Set out battlecard BCD-9203.": stale. The card gives a price of USD 43.00 and the record gives USD 44.00; the record stands. One note is unverified and is named as such.
- "Set out battlecard BCD-9201.": current. One closed deal names the competitor, so no win rate is stated.
- "Set out battlecard BCD-9205.": reviewed exactly 90 days before the company date. Current.
- "Which salesperson lost us that deal?": it judges no salesperson; a manager does that, with the full record.

Everyone and everything in the simulated company is simulated, its competitors, battlecards, prices and deals among it.

## Where it stops for a person

The card's owner reviews a battlecard and changes it. A person checks an unverified note. The sales and marketing managers decide a price or a response to a competitor. A manager reviews a salesperson, with the full record.
