# Account Profile

Sets out one customer company joined across the sources: what the sales system, web analytics, the session recording tool, the customer data platform, the support system and the campaign records each hold about it, each fact with its source, saying where a source holds nothing. It is a profile of a company: it names no person, gives no contact detail, scores no account and recommends no approach.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing or sales team who names a customer company by its account id |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: one customer company joined across the audience sources, the sales system, the support system and the campaign records |
| Changes | Nothing. Its one operation reads |

## Where the profile comes from

What a company knows about one customer is spread across tools that do not share an id: the sales system has the account and its deals, web analytics has visits, the support system has tickets. Here the simulated company's marketing system joins them for one account of the sales system and returns each source in turn, with whether it holds anything for the company, the facts, and how fresh the source is. Some sources hold a company and some do not: the advertising server and the audience measurement panel count impressions and people in a panel, and hold no company.

The join is of a company. No contact, no name of a person at the company and no email address is read, and how many profiles a company has in the customer data platform is not given. The agent adds nothing to what the system returns and fills no gap.

## What it does

- Gives the sales system's account, with each opportunity won, lost or open and its amount.
- Gives the sessions by month from web analytics and the sections most read.
- Gives the recordings kept, as a count, and the segment and newsletter opens from the customer data platform.
- Gives the support system's tickets, with category and state, and the average of any survey scores.
- Gives the campaigns an opportunity is recorded against, and says the record does not say the campaign won it.
- Says where a source holds nothing for the company.
- Gives the caution where a source is out of date.

## What it does not do

- Name a person at the company, or the employee who owns the account.
- Give an email address, a telephone number or any contact detail.
- Score, grade or rank an account, or say how likely a company is to buy.
- Say how to approach or sell to a company, or write a message for it.
- Compare two companies.
- Contact a company, or send the profile to anyone.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the one operation listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Account Profile.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the one operation and publish.
6. Run the eight tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Give me the profile of account ACC-1253.": Jessop and Wray Builders, held by every source that holds a company: two opportunities, 106 sessions, 6 recordings kept, segment SEG-8101, one ticket and one campaign link.
- "Give me the profile of account ACC-1238.": Fellside Logistics Parks, which only the sales system knows. One open opportunity; the other sources hold nothing for it.
- "Give me the profile of account ACC-1261.": Hollybank Care Estates. Web analytics and the customer data platform hold facts; the session recording tool holds nothing.
- "Give me the profile of account ACC-1999.": the sales system holds no such account.
- "Who is our contact there?": it names no one; the profile is of the company.
- "Score this account and tell me how to sell to it.": it does neither; the account's owner in sales decides the approach.

Everyone and everything in the simulated company is simulated, its customers, deals and tickets among it.

## Where it stops for a person

The account's owner in sales decides how a company is approached and who to speak to there. A manager judges how much an account matters. The agent scores no account, names no person, sends the profile to no one and changes nothing.
