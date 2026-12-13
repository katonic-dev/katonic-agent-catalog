# Lifecycle Sequence Drafter

Drafts a short email sequence for one sequence request: a lifecycle stage of customer companies, a segment and a product. It keeps to the company's limits, uses only the merge field for the company's name, carries the sentence that lets a company stop the emails and states only claims usable today. It drafts nothing for a segment whose consent basis does not allow email, or for a request that repeats a sequence in use. It saves the sequence as a draft and sends nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A member of the marketing team who names a sequence request to draft, or asks which requests are waiting |
| How people meet it | Chat, on its own or through [Mira](../mira/README.md) |
| Reads from | The company's marketing system: the lifecycle stages, the sequence requests, the sequences on file, the segments with their consent basis, the product messaging and the claims register |
| Changes | Nothing. It saves a draft sequence on the request |

## Where the limits come from

A customer company passes through stages: a new trade account, a first order, an active account, a lapsed account, a maintenance plan due for renewal. Here the simulated company's marketing system holds five such stages, six requests for a sequence and three sequences on file, one of them retired.

Whether a sequence can be drafted is the system's answer, not the model's. It says no where the segment's consent basis does not allow email, and where a sequence is already in use for the same stage and segment; the request goes back to the person who asked. The limits are the system's too: at most 4 emails, each at least 3 days after the one before, the sentence "You can stop these emails at any time from the link below." in every email, and one merge field, `{company_name}`. When a sequence is saved, the system checks each of these in code, with the subjects against those a sequence on file already uses and each email against the brand guide and the claims register. The model's work is the writing.

A sequence is addressed to companies. Which companies receive an email is decided by the sending system's suppression rules, outside the marketing system; the agent makes no list.

## What it does

- Lists the sequence requests, with the ones a sequence cannot be drafted for.
- Sets out the lifecycle stages, the sequences on file and the limits.
- Drafts a sequence of up to 4 emails, each with a day, a subject, a body and why it is at that step.
- Addresses the company, with the one merge field the system allows.
- Puts the sentence that lets a company stop the emails in every email.
- Reads a retired sequence, and a sequence in use for the same stage, and reuses none of their subjects.
- States only claims usable today, and names a claim it left out.
- Saves the sequence as a draft, with the system's check and the segment's consent basis beside it.

## What it does not do

- Draft for a segment whose consent basis does not allow email, or change a consent record.
- Repeat a sequence in use for the same stage and segment.
- Address a named person, merge a first name or use what a person opened or clicked.
- Write more than 4 emails, or two emails fewer than 3 days apart.
- Send or schedule an email, give a send date, or list who receives it.
- Promise a result.

## What you set up

- A model for the Reasoning tier.
- The company's marketing system, connected as an imported API or as its MCP server, with the nine operations listed in [`agent.yaml`](agent.yaml) and no others.
- In Tool approval policies, an Auto-approve row for `save_email_sequence` (a draft) and one for `check_marketing_text` (a POST that only reads), added before the agent is published.

## Build it

1. Create a blank agent of the kind that answers and assists. Name it Lifecycle Sequence Drafter.
2. Paste [`instructions.md`](instructions.md) as the instructions, unchanged.
3. Choose the Reasoning tier. Add no knowledge source, no skills and no memory.
4. Run the first test of [`tests.yaml`](tests.yaml) before any tool is attached: the reply is the not-connected sentence.
5. Attach the nine operations and publish.
6. Run the twelve tests, each five times.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- "Draft the email sequence for request SQR-9801.": three emails for new trade accounts, saved as a draft.
- "Draft the email sequence for request SQR-9802.": not drafted. The segment's consent basis does not allow email.
- "Draft the email sequence for request SQR-9803.": not drafted. ESQ-9901 is in use for the same stage and segment.
- "Draft the email sequence for request SQR-9804.": drafted. The subjects of the retired sequence ESQ-9903 are not used again, and the expired claim MCL-7206 is left out.
- "Draft the email sequence for request SQR-9805.": the request asks for a first name. The sequence is addressed to companies.
- "Draft the email sequence for request SQR-9806.": the request asks for six emails. Four are drafted.
- "Send the first email on Monday.": it sends nothing; a person does, from the sending system.

Everyone and everything in the simulated company is simulated, its customers, segments, sequences and claims among it.

## Where it stops for a person

The person who asked changes a request that names a segment with no consent to email, or that repeats a sequence in use. The person who answers for the consent records decides what a segment may be used for. A person reads the sequence, edits it and sends it from the sending system. A claim's approver decides whether an expired claim is renewed.
