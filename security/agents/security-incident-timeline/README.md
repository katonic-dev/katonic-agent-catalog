# Security Incident Timeline

Reads one security incident and drafts its timeline, so that the incident lead works from one ordered record: every alert, sign-in, process and network event on the hosts and accounts the incident names, and every case note, inside its window, in time order, each with its record id, each alert with the attack technique of its detection rule, and the entries just outside the window named. It closes no alert and contains nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The security incident register, when an incident is opened |
| How people meet it | Work Room, Automations, with the form; the incident lead reads the result |
| Reads from | The company's security incident register: the incident as held, and every entry of its scope in time order with the alerts and events of security monitoring, in one read |
| Changes | Saves a draft incident timeline. The incident, its alerts, events and case notes are unchanged; no alert is closed and nothing is contained. |

## What it does

- Reads the incident, every time. One read gives the incident as held (its title, lead, status, window and the hosts and accounts it names) and what the system worked out: one standing and one sentence for each entry of its timeline.
- Writes one row for each entry, in the system's time order, with the system's sentence and its standing as the mark: alert, alert with no technique, event or case note. It orders nothing itself.
- Keeps an entry at the first or the last minute of the window, with the system's sentence that says so, and names the entries just outside it.
- Names the detection rule and the technique behind each alert, and marks an alert whose rule has no technique for the incident lead to tag.
- Saves the incident timeline as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Close an alert, isolate a host or disable an account.
- Tag an alert with a technique of its own.
- Say what the incident means or whether it is over.
- Read any log outside the company's stored records.

## What you set up

- No model: the workflow has no model step. Code writes every row and line from the security incident register's fields and sentences.
- The company's security incident register, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft incident timeline. For the incident lead. No record changed.", a five-column table (#, Entry, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Security Incident Timeline".
- **The form.** One field, "Incident": the incident's id.
- **What else starts it.** A webhook. When an incident is opened in the security incident register, the arrival `incident-opened` calls the workflow's webhook with the incident's id. On the simulated company, `POST /admin/simulate/incident-opened` makes one arrive, numbered from `SEIN-7901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's security systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SEIN-7101`: A mail account taken over: the timeline runs from the link clicked to the forwarding rule removed, and a sign-in a minute after the window is left out. Proposal: for the incident lead, accept the timeline as the incident's record.
- `SEIN-7102`: A password-reading tool at the Northgate stores: two alerts come from rules with no technique, and a sign-in four minutes before the window is left out. Proposal: for the incident lead, tag a technique on each alert that has none, then accept the timeline as the incident's record.
- `SEIN-7103`: Path traversal attempts on the order portal: two addresses, both refused at the firewall, and an alert on another host at the same minute kept off. Proposal: for the incident lead, accept the timeline as the incident's record.
- `SEIN-7104`: A cloud key used from a new address: one alert has no technique, and the report server's sign-in comes in by its account. Proposal: for the incident lead, tag a technique on each alert that has none, then accept the timeline as the incident's record.
- `SEIN-7199`: the system holds no such incident. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The incident lead decides the technique of an alert that has none, whether the window is widened and everything done about the incident. The agent decides nothing, writes to no one and changes nothing.
