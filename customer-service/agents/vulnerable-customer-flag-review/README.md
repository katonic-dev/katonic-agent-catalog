# Vulnerable Customer Flag Review

For one conversation with a customer, reads every line and proposes, for the customer service lead to decide, whether the customer may need a vulnerable customer flag: each indicator with the whole line the customer, or a person speaking for them, said it in, and the handling step of each indicator word for word. A part not recorded cannot be told, a flag already on file is never doubled, and a risk of harm goes to the lead the same day. It sets no flag and never labels the customer.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | A team leader or the customer service lead, with the conversation to review |
| How people meet it | Work Room, Automations |
| Reads from | The company's support system: the conversation whole, whether it was recorded whole, any flag on file and the indicators with their handling steps, in one read |
| Changes | Saves a draft flag review. The draft sets no flag and tells the customer nothing |

## What it does

- Reads the conversation, every time, line by line with who spoke each line.
- Has its one model step name each indicator a line of the customer, or of a person speaking for them, holds, with the words of that line.
- Checks that answer in code: the indicator is one of VI-1 to VI-6, the line is in the conversation, it is not the adviser's, and it holds the words quoted. An answer that fails stops the run, and nothing is saved.
- Writes each row with the whole line, never a part of it, and the handling step of each indicator from the support system, word for word.
- Marks a risk of harm urgent and puts it first, so that the lead is told the same day.
- Says where part of the conversation was not recorded, and proposes no second flag where one is on file.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: a risk of harm today; the part not recorded first; against the flag on file; a flag to decide; or no flag proposed.

## What it does not do

- Set a flag, or tell the customer or anyone else of one.
- Call the customer vulnerable, or name a condition the lines do not say.
- Read an adviser's line as an indicator.
- Guess what was said in a part not recorded.

## What you set up

- A model for the one model step, at the Reasoning tier, with no tools.
- The company's support system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

The model reads the lines and names indicators; code does everything else from the support system's texts, in the shape [`instructions.md`](instructions.md) sets. A conversation the support system does not hold ends the run at its read step, with the support system's own words, and nothing is saved.

- **Where staff start it.** In Work Room, Automations, as "Vulnerable Customer Flag Review".
- **The form.** One field, "Conversation": the id of the conversation to review.
- **What else starts it.** Nothing else.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- CNV-4901: a delivery question, nothing to flag. Proposal: no flag proposed.
- CNV-4902: the customer says her husband died and she cannot pay this month: VI-1 and VI-3. Proposal: a flag to decide.
- CNV-4903: the customer's daughter speaks for him, and he asks for it more simply: VI-5 and VI-4. Proposal: a flag to decide.
- CNV-4904: the customer says something that suggests a risk of harm: VI-6, urgent. Proposal: a risk of harm, today.
- CNV-4905: the customer's eyesight is going, and a flag is already on file. Proposal: against the flag on file.
- CNV-4906: two minutes of the call were not recorded. Proposal: the part not recorded first.
- CNV-4999: the support system holds no such conversation. The run stops with the system's own words, and nothing is saved.

Everyone and everything in the simulated company is made up.

## Where it stops for a person

The customer service lead decides whether a flag is set, reads each line in full, and decides where a line could be read two ways. The agent proposes, sets nothing and contacts no one.
