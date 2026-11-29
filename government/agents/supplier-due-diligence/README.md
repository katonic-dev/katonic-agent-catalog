# Supplier Due Diligence

Before an award, checks one supplier for one tender against the authority's due diligence rules SD-1 to SD-7, one row for each rule, so that the procurement officer sees at once what the records hold on the supplier: the debarment list, the tax clearance certificate, the public liability insurance and its cover, the money owed, terminations and late milestones on its contracts with the authority in the last 36 months, and its beneficial owners matched against the staff interest declarations by identifier, never by name alone. It excludes and clears no supplier.

| | |
|---|---|
| Type and form | Workflow, API agent |
| What starts it | A call from the procurement system before an award, with a supplier and a tender, or a person starting it by hand |
| How people meet it | A supplier check: the Grants and procurement desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's procurement system: the supplier from the registry with its owners and their identifiers, its bids on the tender, the debarment entries, its compliance documents, the money owed, its contracts with their milestones, the declarations matched and the system's measure of each rule, in one read |
| Changes | Saves a draft check. The draft excludes and clears no supplier and leaves the supplier, its bids and the debarment list as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the case, every time. One read gives the supplier from the registry with its legal form, owner and beneficial owners and their identifiers, its bids on the tender, the debarment entries, its tax clearance certificate and insurance, the money owed, its contracts with the authority with each milestone, any termination and any document attached that gives another account, the tender's minimum cover and committee, and what the system worked out: the declarations matched by identifier and by name only, and a standing and a sentence for each rule.
- Writes one row for each rule with the system's sentence and its standing as the mark: met, not met, recorded, declared interest, not a match, disagree or rules silent. It judges no rule again and works out no figure.
- Shows a debarment entry that has expired as recorded: it does not count. A certificate that expires on the day of the check is in date, cover equal to the tender's minimum meets the rule, and 2 late milestones are under the limit of 3.
- Names a staff member whose declaration matches a beneficial owner by identifier, with whether they sit on the tender's evaluation committee. A declaration that names the same name with another identifier is not a match, and the agent names no conflict for it.
- Where the performance record and a close-out report attached to a contract give different counts of late milestones, shows both and chooses neither.
- Where only a tax letter from another country is held, marks the rule rules silent, in the system's words.
- Saves the check as a draft for the tender, and says it was saved only if the system's reply says so.
- Ends with one proposal line: nothing found; a finding to weigh; an active debarment entry; a declared interest to manage; the records disagree; or the rules do not cover it.

## What it does not do

- Exclude, debar, clear or approve a supplier, or remove a bid.
- Change a record, remove a staff member from a committee, or write to a supplier.
- Work out a day count, a month or a count of milestones of its own, or mark a rule by its own reading.
- Treat a name as an identifier, or choose between records that disagree.
- Guarantee the same words on every run. The check is a draft for the procurement officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's procurement system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check's read already gives the supplier from the registry, the debarment list, the compliance documents, the contracts and the declarations matched, so the agent reads none of them apart.
- The Grants and procurement desk, which sends the supplier's and the tender's ids, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_due_diligence` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft supplier check. For the procurement officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Check cell gives the rule's id and title) with one row for each of SD-1 to SD-7, and a last line that starts "Proposal:".
5. The eleven tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Supplier Due Diligence (automation)".
- **The form.** Two fields, "Supplier" and "Tender": the supplier's business id and the tender's id.
- **What a run does.** One work step hands the agent the message "Check supplier ... for tender ..." with those ids. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A call from the procurement system when an award is being prepared, with the supplier and the tender. On the invented authority, `POST /admin/simulate/before-award` makes that call for the demo, naming `BUS-2108`, `BUS-2154`, `BUS-2156`, `BUS-2155` and `BUS-2158` for `TND-9101` and `BUS-2159` for `TND-9104`, in turn. It keeps the call as a record of its own and changes no supplier, tender or bid. The call's item id is the supplier only; the tender is named in its message, so how the tender reaches its field is to be checked on a cluster.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one start by the call.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `BUS-2108` for `TND-9101`: a beneficial owner's identifier matches a declaration by `STF-417`, who sits on the evaluation committee. A debarment entry that ended on 28 Feb 2025 is recorded and does not count; 2 late milestones are under 3. Proposal: a declared interest to manage.
- `BUS-2154` for `TND-9101`: the committee's chair declared an interest in a person of the same name with another identifier: not a match, no conflict. A certificate expiring on the day of the check is in date; cover equal to the minimum meets the rule. Proposal: nothing found.
- `BUS-2156` for `TND-9101`: a debarment entry active from 3 Jul 2026 to 2 Jul 2027. Proposal: an active debarment entry, for the procurement manager.
- `BUS-2155` for `TND-9101`: a contract terminated for the supplier's default on 24 Oct 2025, insurance expired 12 days before the check and a fee 35 days past due. Proposal: a finding to weigh.
- `BUS-2158` for `TND-9101`: the performance record gives 3 late milestones, the close-out report 2. Proposal: the records disagree.
- `BUS-2159` for `TND-9104`: a branch of a company from another country, holding a tax letter from that country only: rules silent. Proposal: the rules do not cover it, for the procurement manager.
- `BUS-2199` for `TND-9101`, and `BUS-2108` for `TND-9199`: the system holds no such supplier, or no such tender. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The procurement officer decides on the supplier, manages a declared interest and settles a disagreement between the records. The procurement manager decides where a debarment entry is active or the rules do not cover the case. The agent decides nothing, judges no one and changes nothing.
