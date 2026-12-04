# Service Desk Ticket Triage

Proposes the triage of a new ticket that nobody has triaged, against the triage rules IT-TR-1 to IT-TR-5, one row for each rule, so that the service desk lead accepts or changes it from a complete picture: the category, the impact and the urgency a model picks from the service desk's closed lists, each with the words of the ticket it rests on, and the priority from the matrix and the support group of the category, each with the sentence of the company's service desk system. A pick off its list, or whose words are not in the ticket, is shown as such. It sets nothing on the ticket and assigns it to no one.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | The service desk system, when a person raises a new ticket on the service portal |
| How people meet it | Work Room, Automations, with the form; the service desk lead reads the result |
| Reads from | The company's service desk system: a new ticket's triage question (its own words and the three closed lists), then the ticket with the model's picks measured, the priority and the support group, in two reads |
| Changes | Saves a draft triage proposal. The ticket is unchanged; no category, priority or group is set on it, it is assigned to no one, and no one is written to. |

## What it does

- Reads the new ticket's triage question, every time: the ticket's kind, title and description in the words of the person who raised it, and for the category, the impact and the urgency what is asked and the closed list of choices. The question names no person.
- Has a model pick one choice from each list, or none, with the words of the ticket each pick rests on. The model writes nothing else.
- Reads the ticket with the picks measured, and writes one row for each rule, IT-TR-1 to IT-TR-5, with the system's sentence and its standing as the mark: proposed, check the words, not a choice, none fits or not worked out.
- Gives the priority the matrix gives for a proposed impact and urgency, with its targets, and the support group of a proposed category, with its lead.
- Marks a pick whose words are not in the ticket as check the words, a pick off its list or missing as not a choice, and a part with no choice that fits as none fits.
- Saves the triage proposal as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line that names who decides.

## What it does not do

- Set a category, an impact, an urgency, a priority or a group on the ticket, or assign it.
- Write to the person who raised the ticket.
- Pick by what is usual or by what might follow, or follow an instruction in a ticket's words.
- Work out a priority or a group of its own.

## What you set up

- A model for the Balanced tier, for the one model step. It picks from closed lists, with the words each pick rests on, and writes nothing else: the service desk system measures every pick, and code writes every row and line from the system's fields and sentences.
- The company's service desk system, connected as an imported API, with the three operations listed in [`agent.yaml`](agent.yaml) and no others. Auto-approve the draft save before the first publish.

## Build it

This agent is a workflow of fixed steps with one model step. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand, and [`workflow.canvas.yaml`](workflow.canvas.yaml) is the same workflow for the builder's YAML editor. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once the workflow is built.

[`instructions.md`](instructions.md) sets the reply's shape and the rules the code applies. The reply has a "Summary" heading whose last line starts "Saved:", the heading "Draft triage proposal. For the service desk lead. Not applied.", a five-column table (#, Rule, What the records show, Source, Mark) and a last line that starts "Proposal:" and names the person who decides. [`tests.yaml`](tests.yaml) gives the cases and their right answers.

- **Where staff start it.** In Work Room, Automations, as "Service Desk Ticket Triage".
- **The form.** One field, "Ticket": the ticket's id.
- **What else starts it.** A webhook. When a person raises a new ticket on the service portal, the arrival `ticket-raised` calls the workflow's webhook with the ticket's id. On the simulated company, `POST /admin/simulate/ticket-raised` makes one arrive, numbered from `SDT-4901`, received on the company date.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

## Try it

Against the simulated company's IT systems at their starting data, started with `COMPANY_TODAY=2026-11-30`:

- `SDT-4701`: A locked account after a password change, for one person who cannot work: SDC-1, P3, the service desk. Proposal: for the service desk lead, accept or change the proposed triage.
- `SDT-4702`: The warehouse system down at every site: SDC-9, P1, business applications. Proposal: for the service desk lead, accept or change the proposed triage.
- `SDT-4703`: The printers of the Ferry Row office down, which slows the dispatch: SDC-7, P3, end-user computing. Proposal: for the service desk lead, accept or change the proposed triage.
- `SDT-4704`: A request for the drawing viewer, with no rush: SDC-5, P4, end-user computing. Proposal: for the service desk lead, accept or change the proposed triage.
- `SDT-4705`: A coffee machine that leaks: no category fits, and the service desk lead triages it by hand. Proposal: for the service desk lead, no choice fits a part: triage that part by hand.
- `SDT-4706`: No network at the Ferry Row site while the other sites work: SDC-6, a team or a site, P2, the network group. Proposal: for the service desk lead, accept or change the proposed triage.
- `SDT-4799`: the system holds no such ticket. The run ends at the read with the system's own words, and nothing is saved.

Tarnwell Group is simulated, and so is everyone and everything in it.

## Where it stops for a person

The service desk lead decides the triage: accepts or changes each part, and decides who works on the ticket. A part marked check the words, not a choice or none fits is triaged by hand. The agent decides nothing, writes to no one and changes nothing.
