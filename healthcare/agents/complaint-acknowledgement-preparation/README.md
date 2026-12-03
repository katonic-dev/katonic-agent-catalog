# Complaint Acknowledgement Preparation

For a complaint as the complainant wrote it, prepares the acknowledgement by the complaints procedure CH-1 to CH-5, so that the complaints manager has it ready to check: the day it is due and whether it is already late, whether the patient's written consent is needed and on file, each point of the complaint in the complainant's own words under one topic, any sentence that tells of harm for the patient safety manager, and a draft letter. It sends nothing and gives no clinical view; the complaints manager checks, signs and sends the acknowledgement.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the quality system when a complaint is logged, or the complaints office by hand |
| How people meet it | A complaint acknowledgement in Work Room, Automations |
| Reads from | The organisation's quality system: the complaint as received with its text, the days the acknowledgement and the full response are due, the consent, the topic list and the text cut into its sentences, in one read |
| Changes | Saves a draft acknowledgement with a draft letter. No letter is sent and the complaint stays as it was |

## What it does

- Reads the complaint, every time, by its id.
- Gives CH-1 Acknowledgement, CH-2 Consent and CH-5 Full response as the system measures them, with the system's sentence.
- Reads the complaint's words, once, with a model: which sentences are the points, the topic of each from the topic list, and which sentences tell of harm. Code refuses any answer whose sentences are not the complaint's own, letter for letter, or whose topics are not on the list.
- Lists each point in the complainant's own words, marked to investigate.
- Where a sentence tells of harm, quotes it under CH-4 for the patient safety manager. Where it is unsure, it counts the sentence.
- Writes the draft letter from fixed sentences: the day received, the points' topics, a request for consent where it is missing, an apology where the acknowledgement is late, and the day the full response is due.
- Saves the acknowledgement as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line for the complaints manager.

## What it does not do

- Send a letter, reply to a complainant, close a complaint or pass anything to the patient safety manager.
- Give a clinical view, say whether harm was done, or judge a member of staff.

## What you set up

- A model at the Reasoning tier, temperature 0, for the one model step.
- The organisation's quality system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built. [`instructions.md`](instructions.md) sets the reply's shape: a "Summary" whose last line starts "Saved:", the heading "Draft complaint acknowledgement. For the complaints manager. Not issued.", a five-column table (#, Rule or point, What the records show, Source, Mark), the draft letter, and a last line that starts "Proposal:".

- **The form.** One field, "Complaint".
- **No approval step.** The run saves a draft and changes nothing else.

## Try it

Against the simulated organisation, started with `HEALTH_TODAY=2026-11-30`.

- `CMP-9401`: Hester Quinlan waited three hours at the eye clinic; acknowledgement due 1 Dec 2026. Proposal: an acknowledgement ready to check.
- `CMP-9402`: Moira Galloway complains for her mother, Winifred Galloway, about lost hearing aids, with no consent on file. Proposal: consent to ask for first.
- `CMP-9403`: Ambrose Kettle was given tablets meant for another patient and felt dizzy and sick. Proposal: a safety concern to pass to the patient safety manager.
- `CMP-9404`: Fenella Royce's complaint about a bill, received 19 Nov 2026, with the acknowledgement 4 working days late. Proposal: an acknowledgement already late.
- `CMP-9405`: a complaint about a broken car park ticket machine with no name and no way to reply. Proposal: the procedure does not cover it.
- `CMP-9499`: the system holds no such complaint. The run ends at the read with the system's own words, and nothing is saved.

## Where it stops for a person

The complaints manager checks, signs and sends the acknowledgement and decides who investigates each point. The patient safety manager decides what is done about harm, the same day. The agent decides nothing and sends nothing.
