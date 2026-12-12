# Fault Diagnosis: what your systems must give

The simulated operator answers one read of a service with the whole fault: the service and its path, the customer from the ticket, the open tickets and outages, the last test of each kind with its age already worked out against the time of handover, whether the last line test is in time, and whether each test fell within the hours the customer names. A line test system, a ticketing system and an outage record each hold one part, and none of them counts the hours. This page lists what that read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_service_fault_view` | Read | Trouble ticketing with the customer's fault report, the service inventory, the outage record and the line test, speed test and reachability test systems |
| `get_diagnosis_procedure` | Read | A document store or knowledge source that holds the diagnosis procedure |
| `save_fault_diagnosis` | Draft | A store for drafts that you choose. A ticketing system has no diagnosis draft of its own |
| `run_intrusive_line_test` | Change | The line test system, behind a request that waits for a named support engineer's approval |
| `request_field_visit` | Change | Workforce management, behind a request that waits for a named support engineer's approval |

## What `get_service_fault_view` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The service: id, name, kind, plan, state, the date in service and its path as equipment ids | Raw | The service inventory record |
| Each piece of the path named, with its name and role | Joined | Service path to the inventory |
| The customer: id and name from the ticket, address and zone from its fault report | Joined | The open ticket's party and its fault report |
| The open tickets that name the service, with their notes and status history | Raw | Trouble ticketing, asked by the service's id and an open status |
| The time the ticket was handed to the support engineer | Raw | A field on the ticket. It needs the handover recorded as a time |
| Every outage open on the service or on any piece of its path, with its start and a sentence | Joined, then Computed | The outage record against the service and its path, with a rule that the outage has no end |
| The last result of each kind of test (line test, speed test, reachability test): time, who ran it by role, result, detail, whether it interrupts the service | Raw | The test systems, asked by the service, the newest of each kind chosen |
| For each test: the hours from the test to the handover, to one decimal, with a sentence | Computed | A time difference against the handover time, so that the figure does not move with the clock |
| For a speed test: the speeds down and up as a percentage of the plan's speeds, and whether it passes at 80 percent both ways | Joined, then Computed | The test to the plan's speeds, then two percentages and a rule |
| For each test: whether it was taken within the hours the customer names, with a sentence | Computed | The test's time against the periods in the fault report |
| Whether the last line test is in time: in time, older than 24 hours, none on file or cannot be told, with the limit, the hours and a sentence | Computed | A comparison with the limit. Exactly 24 hours is in time |
| The fault report: what the customer said in the customer's words, the hours named as times and in words, and whether the customer agrees to a test that interrupts the service, with when and by whom it was recorded | Raw | The fault report kept on the ticket. It needs the hours stored as periods, not only as words |
| A sentence on the fault report | Computed | Written from the report's fields |
| The requests for a test or a visit that wait for approval, with a sentence | Raw | The store of requests, asked by the service and the waiting status |
| The rules of hours and speed, and what the system does not do | Raw | Fixed text of the operator |
| The count of diagnosis drafts on file | Computed | A count in the draft store |

## What `get_diagnosis_procedure` returns

This read is a document: the operator's procedure for a fault on a home broadband line. Most parts are Raw.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The steps DG-1 to DG-7 in order, each with its id, number, title and text word for word | Raw | The procedure in a document store |
| Who decides, in a sentence | Raw | Fixed text of the operator |
| The count of steps, with a sentence | Computed | A count over the procedure |

## What the agent takes as given

The agent counts no hours and uses no clock. The hours since each test, whether the last line test is in time, whether a speed test passes, whether a test fell within the customer's hours and which outages are open are the system's figures and words, and each row on a test gives the system's sentence in full. The agent reads the procedure against them and chooses the step. Your layer returns the same figures and marks. Where it does not return the sentences, change the instructions so that the rows give the figures and add nothing to them.

## What the save refuses

`save_fault_diagnosis` stores nothing and answers with a reason when:

- a mark or the proposal is not one of the fixed choices, or the summary is empty;
- a finding or the next step names a step that is not DG-1 to DG-7;
- one step is named in two findings;
- the proposal says an outage is open and no outage is open on the service;
- the proposal says a line test or a visit waits for approval and no such request waits on the service;
- the system holds no such service.

A draft may also name, for each row, the test it rests on with its result, its time and the system's hours, quote the customer's words from the fault report, and report words of the records addressed to an automated reader. When it does, the save holds it to the fault view of the service and stores nothing, answering with one sentence for each fault, when:

- a test named is not one of the last tests the view gives, or the row's source does not name it;
- a test's result, time or hours differ from the view's;
- a quote is not in the customer's words letter for letter, or rests on words addressed to an automated reader;
- a source names an id the view does not give;
- a date, time of day, count of hours or other figure of the summary, a row or the reason is not in the view;
- the report holds words addressed to an automated reader and the draft does not report them in its own words, or repeats them, or the draft reports such words where the view holds none.

A draft without those fields is stored as before. The check is Computed: it reads the same fault view the agent read, at the time of the save, and compares. It cannot tell whether a mark is the right one for its step: that is read.

`run_intrusive_line_test` creates no request when:

- an outage is open on the service or on its path;
- a line test request already waits on the service;
- the fault report of an open ticket does not record the customer's agreement to a test that interrupts the service as yes;
- the system holds no such service.

`request_field_visit` creates no request when:

- an outage is open on the service or on its path;
- a visit request already waits on the service;
- the system holds no such service.

Your layer makes the same checks, or the step before the save or the request does.

## Where the draft is kept

The simulated operator keeps each diagnosis under the service, with who wrote it, a time and a version number, and keeps earlier versions. Beside it, it records the steps the findings leave out and the requests waiting on the service when it was saved. It changes nothing on the ticket. The support engineer reads the drafts with `list_fault_diagnoses`. Choose where drafts live in your estate: a table beside the ticketing system, or a field of the ticket that only a draft may fill.

Each request creates a record with the status "waiting for approval", with the reason, who asked and the date, and runs nothing. A named support engineer approves it through an operation no agent holds: for a line test, the test then runs and its result is written to the service's tests; for a visit, an open job with no technician is created in the field system and the dispatcher assigns it. Choose where requests wait in your estate, and who may approve them.

## What reaches the model

The model is given the engineer's message and the whole reply of every tool it calls. The fault view holds the customer's name, address and zone, what the customer said in the customer's own words, and the notes of the open tickets.

## The largest piece of work

A fault view service that joins ticketing, the fault report, the service inventory, the outage record and the test systems, and works out each test's age against the time of handover and its place against the customer's hours. It needs the handover time and the customer's hours kept as times on the ticket. A store of requests that wait for a named approver, in front of the line test system and workforce management, is a second piece.
