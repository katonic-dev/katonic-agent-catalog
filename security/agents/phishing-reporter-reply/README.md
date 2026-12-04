# Phishing Reporter Reply

Reads one verdict a security analyst confirmed on a reported campaign and drafts the reply to each employee who reported it, so that the security analyst sends them from a complete list: a reply in the approved wording for the verdict for each person, none to a person already answered, one where a person reported twice, and none where the verdict has no approved wording, each in the sentence of the company's mail protection system. It never sends.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Mail protection, when a security analyst confirms the verdict on a reported campaign |
| How people meet it | Work Room, Automations, with the form; the security analyst reads the result |
| Reads from | The company's mail protection system: the confirmed verdict as held, and a reply worked out for each report of its campaign, in one read |
| Changes | Saves a draft reporter reply set. The verdict and its reports are unchanged; no reply is sent. |

## What it does

- Reads the confirmed verdict, every time. One read gives the verdict as held (the sender, the subject, the verdict and who confirmed it) and what the system worked out: one standing and one sentence for each report.
- Writes one row for each report, in order, with the system's sentence and its standing as the mark: no approved wording, already replied, one reply covers it or reply drafted.
- Gives each drafted reply in the approved wording for the verdict, word for word.
- Drafts one reply for a person who reported twice, and none for a person already answered.
- Saves the reporter reply set as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Send a reply.
- Change the verdict.
- Write a wording of its own, even where the verdict has no approved one.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the mail protection system's fields and sentences.
- The company's mail protection system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft reporter replies. For the security analyst. Not sent.", a five-column table (#, Report, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Phishing Reporter Reply".
- **The form.** One field, "Confirmed verdict": the confirmed verdict's id.
- **What else starts it.** A webhook. When a security analyst confirms the verdict on a reported campaign, the arrival `verdict-confirmed` calls the workflow's webhook with the confirmed verdict's id. On the simulated company, `POST /admin/simulate/verdict-confirmed` makes one arrive, numbered from `SEVC-6901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEVC-6501`: A parcel delivery lure confirmed as phishing, reported by three people, one already answered. Proposal: for the security analyst, send the replies as drafted.
- `SEVC-6502`: A shift swap exercise email, reported twice by one supervisor: one reply. Proposal: for the security analyst, send the replies as drafted.
- `SEVC-6503`: A scanned document lure confirmed as malware, a verdict with no approved wording. Proposal: for the security analyst, no approved wording fits the verdict: write the replies by hand.
- `SEVC-6504`: A site open day sign-up from the company's own events address, confirmed safe. Proposal: for the security analyst, send the replies as drafted.
- `SEVC-6199`: the system holds no such confirmed verdict. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The security analyst decides whether the replies go out, and writes any reply the approved wordings do not cover. The agent decides nothing, writes to no one and changes nothing.
