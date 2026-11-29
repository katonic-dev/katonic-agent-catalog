# Business Licence Application Check

Sets a business licence application against the authority's licence rules LR-1 to LR-9, one row for each rule, so that the licensing officer sees at once where the application stands: the documents and their expiry dates, the zone, the heritage consent, the applicant against the registry's owner, the money owed, any revocation, the inspection, the fee and the premises, each with the measure the authority's licensing system works out. It grants, refuses and conditions nothing.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A business licence application being submitted, or handed to the desk |
| How people meet it | A licence application: the Licensing desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's licensing system: the application with its documents, the business, its owner and its premises from the registry, the money owed, the owner's licences, the inspections of the premises and the system's measure of each of the nine rules, in one read |
| Changes | Saves a draft check. The draft leaves the application and its status as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the application, every time. One read gives the application as received (the business, the applicant, the licence kind, the activity, the premises, the floor area, the fee paid, each document with its expiry date) and what the system worked out: the business, its owner and its premises from the registry, each document in date or not, every entry of money owed with its standing and the days past due, the owner's licences with any revocation, the inspections of the premises, and a standing and a sentence for each rule.
- Writes nine rows, LR-1 to LR-9, each with the system's sentence and its standing as the mark: met, not met, disagree or rules silent. It judges no rule again.
- Shows a paid debt, a debt due on the day of the check and a revocation one day before the window of 24 months, each with the system's sentence that says it does not count.
- Where the application form and the floor plan give floor areas in different fee bands, shows both figures with their fees and chooses neither.
- Where the rules name no such licence kind or the registry holds no premises, marks the rule rules silent with the system's sentence and guesses nothing.
- Saves the check as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; a rule not met; back to the applicant for documents; the records disagree; or the rules do not cover it.

## What it does not do

- Grant, refuse or condition a licence, or waive a fee or a debt.
- Change the application or its status, or write to the applicant.
- Work out a fee, a band, a window or a count of days of its own, or mark a rule by its own reading.
- Fill in a document, a floor area or premises the application does not hold.
- Guarantee the same words on every run. The check is a draft for the licensing officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's licensing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The check's read already gives each rule's title, the registry's business, owner and premises, the money owed and the inspections, so the agent reads neither the licence rules nor the registry apart.
- The Licensing desk, which sends the application's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_licence_application_check` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft licence application check. For the licensing officer. Not issued.", a five-column table (the first column is # and the fifth is called Mark) with one row for each rule, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Business Licence Application Check (automation)".
- **The form.** One field, "Licence application": the application's id.
- **What a run does.** One work step hands the agent the message "Check licence application" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a business licence application is submitted, the arrival `licence-application` calls the workflow's webhook with the application's id. On the invented authority, `POST /admin/simulate/licence-application` makes one arrive, numbered from `LAP-5151`. The cafe counter and the juice bar have no passed inspection of their premises, and the juice bar's fee does not match the fee table; the packing room meets every rule.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the arrival.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `LAP-5101`: Harbourlight Kitchen reopens at 14 Quay Street, in the heritage area. The food hygiene certificate expired on 12 Nov 2026: LR-1 not met, every other rule met. Proposal: back to the applicant for documents.
- `LAP-5102`: Cinder Lane Bakery. A fee due on the day of the check and a revocation one day before the window do not count. Every rule met.
- `LAP-5103`: Marsh Lane Takeaway at a residential address: LR-2, LR-5 (59 days past due) and LR-7 not met. Proposal: a rule not met.
- `LAP-5104`: Ferry Row Hardware. The form gives 240 square metres and the floor plan 262, in different fee bands: LR-8 disagree. Proposal: the records disagree.
- `LAP-5105`: Lantern Noodle Cart asks for a licence kind the rules do not name, with no premises: six rules silent. Proposal: the rules do not cover it.
- `LAP-5199`: the system holds no such application. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The licensing officer decides on the application and settles a disagreement between the records with the applicant. Where the rules do not cover the application, the licensing manager decides how it is dealt with. The agent decides nothing and changes nothing.
