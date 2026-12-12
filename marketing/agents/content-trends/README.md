# Content Trends

Says which sections of the website and which published pieces are rising, falling, steady or too little to say, with the six months' figures and the change, by the system's three-month rule. It flags a piece whose views rise while its enquiries fall. It gives no cause and does not say what to write next.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks what is rising or falling, for the whole website, one section or one published piece |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the sessions and enquiries of each section of the website, and the views and enquiries of each published piece, month by month |
| Changes | Nothing. Its one operation reads |

## Where the labels come from

A figure that is higher this month than last is easy to call a trend, and two months of movement are often nothing more than that. Here the simulated company's marketing system holds six months of figures for each section of the website and each piece of the content library, and works out a label for each in code by one rule: rising or falling only when the figure moved the same way in each of the newest three months; steady when none of the newest three months moved by more than 5% of the month before; otherwise too little to say. Fewer than four months of figures is too little to say. The system gives the reason for each label as a sentence, and marks a piece where views and enquiries move apart.

The agent works out no label and changes none. A section that is a quarter up on the oldest month, after two months of movement, is reported as too little to say, with its figures.

## What it does

- Gives each section's label for sessions and for enquiries, with the figures of every month held, the change as a number and a percentage, and the system's reason.
- Gives in full every published piece whose views are rising or falling.
- Flags a piece whose views rise while its enquiries fall, or the other way round.
- Reports one section with the pieces on its products, where the message names a section.
- Reports one piece in full, where the message names one.
- Writes "too little to say" where the system does, and does not call it a rise or a fall.

## What it does not do

- Say why a section or a piece rose or fell.
- Say what to write, publish, update or take down next, or recommend a topic.
- Work out a label of its own, or call two months of movement a trend.
- Forecast a figure or promise what a piece will bring.
- Judge or name the author of a piece.
- Publish, edit or take down a piece, or send the report to anyone.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the one operation listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Content Trends.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the one operation and publish.
6. Run the nine tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Which sections of the website are rising and which are falling?": press-fit fittings is rising, 4,200 sessions to 5,130; valves is falling, 3,900 to 2,990; three sections are steady and two are too little to say.
- "Is the brackets and supports section on the way up?": too little to say. Its sessions moved up for the newest two months only.
- "Show me the content trends for the valves section only.": the one section and the three pieces on its products.
- "Are there any published pieces where the views are going up but the enquiries are going down?": one, CLB-7629. Views 980 to 1,270, enquiries 16 to 9.
- "Why is the valves section losing readers?": it does not say; the marketing manager decides what the figures mean.
- "So what should we publish next month?": it does not say; the owners of the editorial calendar decide.

Everyone and everything in the simulated company is simulated, its website figures and published pieces among it.

## Where it stops for a person

The marketing manager draws the conclusion from the figures. The owners of the editorial calendar decide what is written next. A person decides what to do about a piece whose views rise while its enquiries fall. The agent changes nothing and sends the report to no one.
