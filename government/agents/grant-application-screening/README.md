# Grant Application Screening

Screens a grant application to the authority's community fund against the fund criteria GC-1 to GC-9, one row for each criterion, so that the grants panel secretary sees at once where the application stands: the legal form against the round's lists, the project sites, the amount against the cap, the match funding against the minimum, the budget against the project cost, the planned dates against the project window, grant reports owed on earlier grants and money owed, each with the grants system's measure. It keeps the amount applied for apart from any amount awarded, and names each staff member who declared an interest in the applicant in a row of their own: that changes who decides, never the screening. It awards nothing.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock each working day at 07:00, once for each application of a round that closed the working day before, or a member of the grants team |
| How people meet it | A grant application: the Grants and procurement desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's grants system: the application with its round, the applicant from the registry with its legal form and owners, the grant reports and money owed, the interest declarations and the system's measure of each criterion, in one read |
| Changes | Saves a draft screening. The draft awards nothing and leaves the application, its status and the amount awarded as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant, the project sites, the planned dates, the project cost, the amount applied for, the match funding, the budget lines, the amount awarded and the documents) with its round, and what the system worked out: the applicant from the registry with its legal form, the grant reports and money owed with their standing, the interest declarations with whether each staff member sits on the round's panel, and a standing and a sentence for each criterion.
- Writes two rows first, the amount applied for and "Amount awarded: none; the grants panel decides", then one row for each criterion with the system's sentence and its standing as the mark: met, not met, disagree or rules silent. It judges no criterion again and works out no figure.
- Marks match funding exactly on the minimum and an amount equal to the cap as met, with the system's sentence that says so. A report received late is not overdue, and a debt due on the day of the screening is not past its due date.
- Where the application form and the project plan attached give different planned dates, shows both and chooses neither.
- Where the applicant's legal form is on neither of the round's lists, marks GC-1 rules silent and places the form on no list.
- Names each staff member who declared an interest in the applicant in a GC-9 row of their own: keep off the panel when they sit on the round's panel, recorded when they do not. GC-9 never counts against the applicant and never changes the proposal.
- Names the applicant by its business id and trading name, and writes no name of its owners.
- Saves the screening as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every criterion met; a criterion not met; back to the applicant, the budget does not add up; the records disagree; or the criteria do not cover it.

## What it does not do

- Award or refuse a grant, or set an amount.
- Change the application or its status, write to the applicant, or arrange who sits on the panel.
- Work out a percentage, a shortfall, a sum, a day count or a date of its own, or mark a criterion by its own reading.
- Choose between the application form and the project plan where they disagree, or place a legal form on a list the round does not name.
- Guarantee the same words on every run. The screening is a draft for the grants panel secretary. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's grants system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The screening's read already gives the round, the applicant from the registry, the reports, the money owed, the declarations and the criteria's measures, so the agent reads none of them apart. The clock's run lists the applications; the agent does not.
- The Grants and procurement desk, which sends the application's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_grant_screening` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft grant screening. For the grants panel secretary. Not issued.", a five-column table (the first column is # and the fifth is called Mark; the Criterion cell gives the criterion's id and title) with the two amount rows first, one row for each of GC-1 to GC-8 and GC-9 as one row or one row for each declared staff member, and a last line that starts "Proposal:".
5. The nine tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Grant Application Screening (automation)".
- **The form.** One field, "Grant application": the application's id.
- **What a run does.** One work step hands the agent the message "Screen grant application" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A clock, each working day at 07:00. The grants system's list of applications, read with closed on set to "working day before", gives the submitted applications of the rounds that closed that day, and the clock starts one run for each with the application's id. A withdrawn application is not listed. On the invented authority on 30 Nov 2026 that day is Friday 27 Nov 2026, round `GRD-84` closed then, and the runs are `GAP-8101` to `GAP-8105`. On a day after which no round closed the list is empty and nothing starts. Whether the platform's schedule can start one run for each listed application is to be checked on a cluster.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the clock.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `GAP-8101`: a community garden from a registered charity. Match funding exactly 20.0% of the cost meets the minimum; a report received 5 days late is not overdue. Every criterion met. `STF-413` Corvin Ashby, a trustee, sits on the panel: keep off the panel, in a row of his own. Proposal: every criterion met.
- `GAP-8102`: a play street from a residents' association. Match funding 19.6%, USD 80.00 short; a report 40 days overdue. `STF-424` declared an interest and is not on the panel: recorded. Proposal: a criterion not met.
- `GAP-8103`: a repair cafe whose budget lines add up to USD 21,500.00, USD 500.00 short of the cost. A fee due on the day of the screening is not past its due date. Proposal: back to the applicant, the budget does not add up.
- `GAP-8104`: allotments, with USD 25,000.00 applied for, equal to the cap, which meets it. The application form ends inside the window; the project plan attached ends 60 days after it. Proposal: the records disagree.
- `GAP-8105`: a school parents' association, a legal form on neither of the round's lists: GC-1 rules silent. Proposal: the criteria do not cover it, for the grants manager.
- `GAP-8199`: the system holds no such application. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The grants panel decides the application and any amount. The grants panel secretary settles a disagreement between the application form and a document attached, and arranges who decides where a staff member declared an interest. Where the criteria do not cover the case, the grants manager decides how the application is dealt with. The agent decides nothing, judges no one and changes nothing.
