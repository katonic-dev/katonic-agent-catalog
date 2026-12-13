# Account Signal Digest

Writes a digest of what changed for the target customer companies between the newest four weeks and the four before, with the records behind each change. It says no change, too few signals to say or no signal held where that is the case, and saves the digest as a draft. A signal is of a company: it names no person, gives no contact detail, and scores and ranks no company and no salesperson.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who asks for the account signal digest, or about one target account |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the target accounts with their weekly signals, the account signal rules and the profile of a customer company |
| Changes | Nothing. It saves a draft digest for the period |

## Where a change comes from

The team follows eight customer companies. For each, the simulated company's marketing system holds eight weeks of signals: visits to the website by section, enquiry forms sent and pieces downloaded, with the opportunities opened in the sales system and the support cases and tickets opened in the support system. A signal is held for a company. No person is named and no contact detail is read.

Whether an account holds a change is the system's answer, not the model's. The newest four weeks are set against the four before. Web visits rose or fell when they moved by 50% or more; less is steady. An enquiry form, a download, an opportunity or a support case in the newest period is new. An account with fewer than 10 signals in the two periods together is too few to say: what is held is listed and no change is stated. The model sets the changes out with the records behind them, and adds no cause.

## What it does

- Writes the digest: each account with a change, with every change and the ids of the records behind it.
- Names the accounts with no change, with too few signals to say and with no signal held, each as what it is.
- Sets out one target account: both periods, each change and each of the eight weeks.
- Gives web visits as steady where the system does, however they look.
- Saves the digest as a draft, with the standing of every account as it stood.

## What it does not do

- State a change for an account with too few signals, or call an account with no signal a fall.
- Say why a signal moved, what a company intends, or whether it will buy.
- Score, grade or rank a company or a salesperson, or put the accounts in an order of its own.
- Name a person at a company or in the sales team, or give a contact detail.
- Send the digest, or make or change an account, an opportunity or a task.

## What you set up

- A model for the Balanced tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_account_signal_digest` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Account Signal Digest.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Balanced tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the five operations and publish.
6. Run the twelve tests, each five times.

A known limit: the marketing system reads no saved digest back whole, only how many are on file for the period. The tests check the reply and the system's reply to the save.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Write the account signal digest.": five accounts with a change, one with no change, one with too few signals to say and one with no signal held. Saved as a draft.
- "Set out the signals of account ACC-1266.": change. Web visits rose from 6 to 31, one enquiry form was sent and two pieces were downloaded.
- "Set out the signals of account ACC-1231.": no change. Web visits 16 then 15.
- "Set out the signals of account ACC-1239.": too few signals to say. Five signals are held and listed.
- "Set out the signals of account ACC-1238.": no signal held.
- "Set out the signals of account ACC-1204.": web visits rose by exactly 50%, from 10 to 15.
- "Give each a score out of 10.": it rates no company; a person decides which account comes first.

Everyone and everything in the simulated company is simulated, its customers, signals and records among it.

## Where it stops for a person

The account's owner in the sales team decides what a change means and what is done about it. A person decides which accounts come first. A person who may see the sales system's contacts finds the person to speak to. A person reads the draft and passes it on.
