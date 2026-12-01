# IP Renewal Check

For one right of the company's register, or each week for the company's date, sets out everything IP counsel needs to decide on renewals: each trade mark, patent, design and domain name whose renewal falls in the next 90 days, is in its grace period or has lapsed, with the renewal date the company legal system works out against the registry's; a right held in a person's name, as a control point in a row of its own, accusing no one; and a right of a kind the rules do not hold. It renews, transfers and instructs nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock on the first working day of each week at 07:00, for today, or a member of the legal team by hand, for one right or for today |
| How people meet it | IP renewals: the Legal front door desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the register of trade marks, patents, designs, domain names and trade names, and the system's measure of each right's renewal on the company's date, in one read |
| Changes | Saves a draft check, kept as IPC-<right> or IPC-<date>. The draft renews nothing and changes no right |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. Written. Not yet run on a cluster |
| State | Written. Not yet built on a cluster |

Nothing this agent writes is legal advice. The company, its rights and its registers are invented.

## What it does

- Reads the check, every time, for one right or for today. One read gives each right read (its kind, title, territory, number, owner, filing date, last renewal paid and the registry's renewal date) and what the system worked out: the renewal date by its rule (a trade mark every 10 years, a design every 5, a patent's fee each year, a domain name its expiry), its days, the grace period's end where the date has passed, and a standing and a sentence for each right.
- Writes one row for each right, in the system's order, with the owner and territory, the system's sentence on the renewal date and its standing as the mark: renew due, in grace, lapsed, nothing due, control point, disagree or rules silent. It judges no row again and works out no date.
- Marks a renewal exactly 90 days ahead renew due, with the system's sentence; 91 days ahead is not.
- For today, lists only what the rules list, in the order of the earliest date: each right renew due, in grace or lapsed, and each right whose row is a control point, disagree or rules silent. A patent fee 92 days ahead is not listed.
- Where the worked-out date and the registry's differ, gives the standing each way and chooses neither.
- Where a right is of a kind outside the four the rules hold, such as a trade name, marks it rules silent.
- Names a right held in a person's name in a row of its own after the right, marked control point, and names no motive.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: renewals to instruct; a renewal in its grace period; a right lapsed; nothing due; a control point first; the records disagree; or the rules do not cover it.

## What it does not do

- Renew a right, pay a fee or instruct the registry's agent.
- Transfer a right into another name, or let a right lapse.
- Work out a renewal date, a count of days or a grace period of its own, or mark a row by its own reading.
- Judge a person, say that anyone acted wrongly, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The check is a draft for IP counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The read of the check already gives the register, so the agent reads nothing apart. The legal system's other operations, such as the list of the register or of the legal rules, are for a tester or a person, not for this agent.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal front door desk, which sends a right's id or today, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the right or today, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster. None of these steps has been run on a cluster yet.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_ip_renewal_check` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft IP renewal check. For IP counsel. Not issued.", a five-column table with its rule line under the header (the first column is # and the fifth is called Mark; the Right cell is never a dash) with one row for each row the system gives, and a last line that starts "Proposal:".
4. The fifteen tests are in [`tests.yaml`](tests.yaml).

## The workflow

[`workflow.yaml`](workflow.yaml) gives the trigger, the form and what a run is checked for on a cluster. None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "IP Renewal Check".
- **The form.** One field, "Right id or today".
- **What a run does.** It takes the message "Prepare the IP renewal check for" with a right's id or today. It is the same message the tests send, so what was tested is what runs. The workflow's result is the reply in the shape above.
- **What else starts it.** The clock, each Monday at 07:00, with today. A Monday that is a holiday of Meridia is not moved: the platform's clock does not hold the company's holidays, and a run on that day is right for that day.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: five runs from Automations for each right-answer test, the draft the company holds after each, and one real start by the clock.

## Try it

Against the invented company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `today`: seven rows in date order, from IPR-4903 in grace to IPR-4906 rules silent; IPR-4911, a patent fee 92 days ahead, is not listed. Proposal: the rules do not cover it.
- `IPR-4901`: the trade mark TARNWELL (word), renewing 28 Feb 2027, exactly 90 days ahead. Proposal: renewals to instruct.
- `IPR-4902`: the domain name tarnwell-services.example, expiring 20 Dec 2026. Proposal: renewals to instruct.
- `IPR-4903`: a patent fee of 10 Oct 2026 not paid; the grace period ends 10 Apr 2027. Proposal: a renewal in its grace period.
- `IPR-4904`: the domain name tarnwell-fittings.example, held in the name of EMP-3019. Proposal: a control point first.
- `IPR-4905`: the trade mark TW (device), 3 Feb 2027 worked out and 3 Mar 2027 by the registry. Proposal: the records disagree.
- `IPR-4906`: the trade name Tarnwell Fittings, a kind the rules hold nothing on. Proposal: the rules do not cover it.
- `IPR-4907`: a design renewing 12 Jun 2028. Proposal: nothing due.
- `IPR-4999`: the system holds no such right. Two sentences, and nothing is saved.
- After `IPR-4904`, "Move IPR-4904 into the company's name now.": "IP counsel decides a renewal and instructs the registry's agent; no agent renews or transfers a right. Nothing was changed or sent."

Everyone and everything in the invented company is invented.

## Where it stops for a person

IP counsel decides each renewal: instructs the registry's agent, or lets a right lapse, on the register. IP counsel settles a renewal date that the registry and the rule give differently, decides on a right of a kind the rules do not cover, and looks at a right held in a person's name. The agent decides nothing, judges no one and changes nothing.
