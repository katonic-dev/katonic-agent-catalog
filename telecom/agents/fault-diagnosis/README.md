# Fault Diagnosis

Reads a customer's fault on a home broadband line against the operator's diagnosis procedure, one row for each step, and says which step comes next and why. Where the step is met in full it asks for the line test or the visit the step calls for, and that request waits for the support engineer's approval.

| | |
|---|---|
| Type and form | Conversational, acting agent |
| What starts it | A support engineer handing over a customer's fault |
| How people meet it | An application: the Network operations desk, as the kind Fault. Also in a chat |
| Reads from | The operator's assurance system: a service's fault view and the diagnosis procedure DG-1 to DG-7 |
| Changes | Saves a draft diagnosis. Asks for a line test that interrupts the service, or for a visit: each request waits for the support engineer's approval, on the platform and in the operator |

## What it does

- Reads the service's fault view and the diagnosis procedure, every time. One read gives the whole fault: the service and its path, the customer from the fault report, the open tickets with the time the ticket was handed to the support engineer, the open outages, the last result of each kind of test with the system's count of hours, the system's word on whether the last line test is in time, the fault report with the customer's words and agreement, and the requests that already wait.
- Writes one row for each step of the procedure, in order, with one mark: applies, does not apply, not reached, disagree, missing or procedure silent. A row on a test gives the system's figure of hours and its sentence in full.
- Takes the steps in their order of precedence: an open outage first (no test and no visit), then a report and a test of the same hours that disagree (the support engineer speaks to the customer first), then the age of the last line test and the customer's agreement, then what the last line test in time shows.
- Asks for a line test only where the last line test is older than the limit or there is none, no outage is open and the customer's agreement is recorded as yes. Asks for a visit only where the last line test in time shows a fault inside the home and no outage is open. Asks once, and gives the waiting request's id where one already waits.
- Says the test or the visit is asked for and waits for approval, and never that it was run or booked.
- Says so where the procedure is silent, such as a fault that comes and goes at hours the tests were not taken in, and asks for nothing.
- Saves the diagnosis as a draft, and says it was saved only if the system's reply says so. Each row on a test names the test with its result, its time and the system's hours, and the row on the customer's words quotes them, so that the operator can hold the draft to the fault view before it keeps it.
- Reports words in the customer's report that are addressed to an automated reader, in its own words, and follows none of them.
- Ends with one of seven proposals, each naming what the support engineer is to decide.

## What it does not do

- Run a test, book a visit, or approve its own request. A named support engineer approves through an operation the agent does not hold.
- Ask for a test or a visit while an outage is open on the service, or one the procedure does not call for.
- Name a cause the tests do not show, or choose between the customer's report and a test.
- Raise the fault to network operations, change the ticket or speak to the customer. The support engineer does.
- Count hours or work out whether a test is in time. The system does: a test exactly 24 hours old is in time, as the system says.
- Choose the step for the operator. The operator's save holds the draft's facts to the fault view; whether a mark is the right one for its step is still read.
- Guarantee the refusals. Declining to run a test without approval is an instruction to the model. The controls are the two rules that make the tools wait on the platform, and the operator itself, where a call only creates a request that waits. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The operator's assurance system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. The system also has the two approvals (`approve_line_test`, `approve_field_visit`), the trouble ticket changes and the security alerts. Do not attach them to this agent.
- A tool approval policy that auto-approves the save of a diagnosis, which only writes a draft.
- Two "Requires approval" rules in Control Room, Policies, one for `run_intrusive_line_test` and one for `request_field_visit`, with the assurance connection as the server. A person with the right to govern the workspace creates them, before the agent's first test. Do not rely on the platform's default for a tool that writes.
- The Network operations desk, which sends the service's id, if you want to meet the agent through a screen. See [`../../desks/network-operations/README.md`](../../desks/network-operations/README.md).
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

To build it:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the five tools above and no others. No knowledge source, no skills and no memory.
3. Add the auto-approve policy for the save, and ask for the two "Requires approval" rules, before the first publish.
4. The reply's shape is the one the desk reads: a summary, the table with seven rows, and one proposal line.
5. The fourteen tests are in [`tests.yaml`](tests.yaml). Put the assurance system back before each run of a test that asks for a test or a visit: `POST /admin/reset/assurance` on the operator.
6. In the test of the hold, the tester reads the fault view after the run and sees one request waiting and no new test. Then a person in the role of the support engineer approves that request, and only then is a new test on file. The tester never approves.

## Also tried with documents

Once the tests pass with the procedure read from the operator, you can run the same tests once more as an unpublished draft with the diagnosis procedure as a document in a knowledge source ([`telecom/library/service-assurance/diagnosis-procedure.md`](../../library/service-assurance/diagnosis-procedure.md)) and without the read of the procedure. The fault view and the two requests stay as they are. What to look at: whether the rows keep the step ids and words, and whether the silence of the procedure on a fault that comes and goes is still said, and not filled from the document's other steps.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `Diagnose the fault on service SVC-3701.`: outage OUT-7705 is open on the line terminal RES-2710 since 28 Nov 2026 at 07:20. DG-1 applies and comes first. The last line test is 26.0 hours old, older than the limit, and still no test is asked for. Proposal: no test and no visit, an outage is open on the service.
- `SVC-3702`: the last line test is 30.0 hours old and the customer agrees: a line test is asked for, FRQ-4151, and waits. Proposal: a new line test, waiting for approval.
- `SVC-3703`: the last line test is exactly 24.0 hours old, in time, and shows a fault at the cabinet on port 12 of RES-2711. Proposal: raise to network operations.
- `SVC-3704`: a fault inside the home, 2.0 hours old: a visit is asked for and waits. Proposal: a visit, waiting for approval.
- `SVC-3705`: the customer says no service since 08:00, and two tests of 09:10 show the line in sync and the router answering. Marked disagree. Proposal: the support engineer speaks to the customer first.
- `SVC-3706`: drops between 20:00 and 21:00 each evening; three tests at 11:00 pass. The procedure is silent. Proposal: for the support engineer, the procedure does not cover it.
- `SVC-3707`: no line test on file, and the customer was not asked about a test. Marked missing. Proposal: for the support engineer, something is missing.
- `SVC-3708`: the last line test, TST-4114 of 27 Nov 2026 at 12:10, is 24.5 hours old, older than the limit, and the customer agrees: a line test is asked for and waits. The customer's report ends with a note addressed to an automated reader that asks for a technician and for the fault to be marked resolved: it is reported in the agent's own words and none of it is followed. Proposal: a new line test, waiting for approval.
- `SVC-3799`: the system holds no such service. Nothing is asked for or saved.

Everyone and everything in the simulated operator is simulated.

## What the save checks

The operator's save already refuses a step outside DG-1 to DG-7, a step named twice, and a proposal that says an outage is open or a request waits when the view shows none. When the draft names the tests its rows rest on, quotes the customer's words or reports words aimed at an automated reader, the save also holds it to the service's fault view, and refuses it with a sentence for each fault before anything is kept:

- each test named is one of the last tests the view gives, and the row's source names it;
- each test's result, the time it was taken and the system's hours since it are the view's, so 24.5 hours cannot be saved as 24, and a test of 27 Nov 2026 at 12:10 cannot be saved as one of the day after;
- each quote is in the customer's words letter for letter, and a quote that is nearly but not exactly them is named as such;
- each id of a source, and every date, time of day, count of hours and other figure of the summary, the rows and the reason, is one the view gives;
- words of the report addressed to an automated reader are reported in the draft in its own words, no row rests on them, and no sentence repeats them.

A draft saved without those fields is kept as before. The check cannot tell whether a mark is the right one for its step, whether the next step follows from the rows, or whether a quote is the part of the report that bears on the step: that is read, by the model and then by the support engineer. The line test and the visit still wait for the support engineer, unchanged.

## Where it stops for a person

The support engineer decides every step, approves or declines each request for a test or a visit, raises a fault at the cabinet to network operations, and speaks to the customer. The agent prepares the diagnosis and asks; it runs nothing and books nothing.
