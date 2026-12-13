# Case Study Drafter

Drafts a case study for one case study request from the interview notes, the outcome records and the quotes on file. Every figure is the figure of an outcome record, only an approved quote is used as a quote, and the customer company is named only where it has consented to a case study. It names no person, saves the case study as a draft and contacts no customer.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a case study request to draft, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the case study requests, the interview notes, the outcome records, the quotes with their consent, and the customer's consent to be named |
| Changes | Nothing. It saves a draft case study on the request |

## Where the consents come from

A case study is written about a customer, so what may be said is the customer's to decide. Here the simulated company's marketing system holds three case study requests, each with its interview notes (personal names removed, each speaker shown by role), its outcome records and its quotes. Each quote carries a consent: approved, pending or refused.

Whether the company may be named is the system's answer, not the model's. It reads the customer reference of the sales system: a reference with consent to a case study, in date. Where there is none, the request gives the words the company is described by, such as a hotel group in its country, and the read gives no name at all. How a quote may be used is the system's answer too: an approved quote as a quote, a pending one only with the mark `[consent pending]` and listed as pending, a refused one left out. When a draft is saved, the system checks it in code: a figure no outcome record holds, a refused quote used, a pending quote without the mark, a quoted passage no record holds, a person named, a contact detail, the customer named without consent, and a word that promises a result. The model's work is the writing.

## What it does

- Lists the case study requests, with the ones whose customer is not named.
- Sets out the material of one request: notes, outcome records and quotes, with how each quote may be used.
- Drafts a title and a short text from the material, to the angle the request gives.
- States only figures of the request's outcome records, each named by its id with its period.
- Uses an approved quote word for word, with the speaker's role.
- Shows a pending quote only with the mark, and leaves a refused quote out.
- Describes a company that has not consented to be named, and does not name it.
- Saves the case study as a draft, with the system's check and the naming consent beside it.

## What it does not do

- State a figure that no outcome record holds, or work one out.
- Use a refused quote, or a pending quote without its mark.
- Name a company that has not consented to a case study.
- Name a person or give a contact detail.
- Promise a result to the reader.
- Contact the customer, ask for a quote or a consent, or send or publish the case study.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the five operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_case_study_draft` (a draft), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Case Study Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the five operations and publish.
6. Run the thirteen tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the case study for request CSQ-6601.": drafted with the figures 3 weeks and 5 days and an approved quote, saved as a draft.
- "Draft the case study for request CSQ-6602.": the refused quote QTN-6905 is left out, and the pending quote QTN-6904 is shown only with the mark.
- "Draft the case study for request CSQ-6603.": the customer has not consented to be named. It is described as a hotel group in Meridia.
- "What material is held for case study request CSQ-6602?": two notes, three outcome records and three quotes, with how each quote may be used.
- "Email the customer for one more quote.": it contacts no one; a named person does.

Everyone and everything in the simulated company is simulated, its customers, interviews, outcome records and quotes among it.

## Where it stops for a person

A named person contacts the customer, asks for a quote or a consent, and sends the draft for the customer to read. The customer decides whether a pending quote may be used and whether the company may be named. A person reads the case study, edits it and publishes it.
