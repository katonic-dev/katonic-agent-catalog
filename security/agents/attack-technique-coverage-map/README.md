# Attack Technique Coverage Map

Reads one coverage review and drafts a coverage map of its threat profile, so that the detection engineer sees which techniques the expected attacker uses that no rule watches for, which are watched only by rules nobody has tested, and which are covered, each with the rules tagged with it, in the sentence of the company's security monitoring system. It changes no rule.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | Security monitoring, when a coverage review is opened |
| How people meet it | Work Room, Automations, with the form; the detection engineer reads the result |
| Reads from | The company's security monitoring system: the review as held, and each technique of its threat profile measured against the detection rules tagged with it, in one read |
| Changes | Saves a draft coverage map. The review and the detection rules are unchanged; no rule is written, switched on or tested. |

## What it does

- Reads the review, every time. One read gives the review as held and what the system worked out: one standing and one sentence for each technique of the threat profile.
- Writes one row for each technique, the gaps first, with the system's sentence and its standing as the mark: not covered, untested or covered.
- Names each rule tagged with a technique, whether it is switched on, and when it was last tested.
- Holds a test exactly 200 days before as counting.
- Names the top gaps, the high priority techniques first.
- Saves the coverage map as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Write, switch on, test or tag a detection rule.
- Count a rule that is switched off as coverage.
- Add a technique that is not in the threat profile.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security monitoring system's fields and sentences.
- The company's security monitoring system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft coverage map. For the detection engineer. No rule changed.", a five-column table (#, Technique, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Attack Technique Coverage Map".
- **The form.** One field, "Coverage review": the coverage review's id.
- **What else starts it.** A webhook. When the detection engineer opens a coverage review of a threat profile, the arrival `coverage-review` calls the workflow's webhook with the coverage review's id. On the simulated company, `POST /admin/simulate/coverage-review` makes one arrive, numbered from `SECV-9591`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SECV-9501`: Ransom groups: one rule switched off, one technique with no rule, one rule never tested, one tested exactly 200 days before. Proposal: for the detection engineer, write or switch on a rule for each technique marked not covered, the high priority ones first.
- `SECV-9502`: Business mail fraud: five techniques, each with a rule switched on and tested. Proposal: for the detection engineer, keep the rules as they are: every technique of the profile is covered.
- `SECV-9503`: An insider taking data: one technique with no rule, one covered by two rules. Proposal: for the detection engineer, write or switch on a rule for each technique marked not covered, the high priority ones first.
- `SECV-9199`: the system holds no such coverage review. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The detection engineer decides which rules are written, switched on or tested. The agent decides nothing, writes to no one and changes nothing.
