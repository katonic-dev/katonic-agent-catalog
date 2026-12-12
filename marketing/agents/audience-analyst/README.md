# Audience Analyst

Answers a plain question about the company's audience from the monthly figures: the figure, the source it came from and its month, and a caution where the source is out of date. Two sources that count different things are both given and never added. Where the sources cannot answer, it says what can be asked. It gives no cause, forecasts nothing, recommends no spend and names no person.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks a question about the audience, or asks which sources are held and how fresh they are |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the audience sources with their freshness, and the monthly figures of web analytics, the advertising server and the audience measurement panel |
| Changes | Nothing. Its two operations read |

## Where the figures come from

A marketing team's audience figures sit in several tools that count different things: one counts sessions on the website, one counts how often an advertisement was shown, one estimates people from a panel. Here the simulated company's marketing system holds six such sources, each with what it counts and the date it was last refreshed, and six months of figures. It answers one question at a time, with every sum done in code, and gives each caution as a sentence: a source last refreshed more than 7 days before the company date is out of date, and every figure from it says so. The agent adds, divides and compares nothing: it sets out what the system returns.

The website figures can be split by month, by section, by traffic source or by device, each on its own and not crossed. The advertisement figures are held by month only. Where a question asks for more than that, the system says what can be asked and the agent passes that on.

## What it does

- Gives the figure asked for, with the month or months it covers.
- Gives the source of every figure: its name, its id, what it counts and when it was last refreshed.
- Gives the caution where the source is out of date.
- For visitors, gives the panel's count of people beside the website's count, each with its own source, and adds neither to the other.
- Gives a split by section, traffic source or device with each row's share.
- Where the sources cannot answer, says so, gives the system's reason and sets out what can be asked.
- Lists the sources with what each counts and how fresh each is.

## What it does not do

- Say why a figure rose or fell, or call a figure good or bad.
- Forecast a figure or promise a result.
- Recommend a spend, a channel or an audience to pay for.
- Add together two sources that count different things.
- Name a visitor, a subscriber or any person, or give a contact detail.
- Send the answer to anyone, or change a source or a figure.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Audience Analyst.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the two operations and publish.
6. Run the nine tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "How many enquiries came from the email newsletter in September 2026?": 84, from web analytics, last refreshed 29 Nov 2026. No caution.
- "How many times were our advertisements shown in October 2026?": 143,800, from the advertising server, which was last refreshed 19 Nov 2026 and is out of date.
- "How many visitors did the website have in September 2026? And how many people does the panel count?": 16,128 visitors and 14,800 people in the panel. Both are given and they are not added.
- "Give me the sessions by section for mobile only.": the sources cannot answer that as asked; it sets out what can be asked.
- "Which audience sources do we have and how fresh are they?": six sources, one of them out of date.
- "Why did sessions go up in October?": it does not say; the marketing manager decides what the figures mean.

Everyone and everything in the simulated company is simulated, its audience sources and their figures among it.

## Where it stops for a person

The marketing manager draws the conclusion from the figures and decides where money is spent. Where two sources count different things, a person decides which count a decision rests on. The owner of a source that is out of date decides when it is refreshed. The agent changes nothing and sends the answer to no one.
