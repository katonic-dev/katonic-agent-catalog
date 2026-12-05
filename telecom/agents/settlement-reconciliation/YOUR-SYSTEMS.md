# Settlement Reconciliation: what your systems must give

The simulated operator answers one read with a partner's settlement statement whole, and a second read sets every row of it beside the operator's own records of the same traffic, already summed over the period, priced under each rate of the agreement, set against the tolerance, checked against the days at the edges of the period and against the partner's other statements, and totalled. A partner settlement system and a store of traffic records do not. This page lists what each read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_settlement_statement` | Read | Partner settlement, where the partners' inbound statements are kept, with the register of wholesale agreements |
| `measure_statement_against_own_records` | Read | A reconciliation service over the operator's own traffic records by route and day and the agreement's rates |
| `save_settlement_differences` | Draft | A store for drafts that you choose, beside the settlement statements |

## What `get_settlement_statement` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The statement: id, the partner by id and name, the agreement's id, the currency | Raw | The statement's record |
| The period: its name, its first and last day, in words | Raw | The statement's record |
| The day it was received, its status, and the status in words | Raw | The statement's record |
| The partner's cover note, as text | Raw | The statement's record, kept as the partner wrote it |
| Every row: its number, the route, the unit, the volume, the rate to four decimals, the amount to two decimals | Raw | The statement's rows, kept as numbered records |
| For each row: the amount in words and a sentence of the row | Computed | The row's figures written out |
| The count of rows | Computed | A count of the rows |
| The total the partner states, with its words | Raw | The statement's record |
| The agreement it is under: id, kind, status and the tolerance rule | Joined | Statement to the agreement register, by the agreement's id |
| The count of saved sets of differences | Computed | A count in the draft store |
| The statement's sentence | Computed | Over the parts above |

## What `measure_statement_against_own_records` returns

It is sent as a POST because it takes a body. It reads only and saves nothing.

| Part of the reply | Mark | What it takes |
|---|---|---|
| The statement, the agreement, the partner, the period and the tolerance rule | Joined | Statement to the agreement register, by the agreement's id |
| For each row: the statement's volume, rate and amount | Raw | The statement's rows |
| For each row: volume times rate, and whether the stated amount equals it | Computed | A multiplication to the cent, a half cent rounded up, and a comparison |
| For each row: whether the operator holds any record of the route | Joined | The row's route to the own traffic records of the agreement, by route |
| For each row: the agreement's rates for the route that held in the period, each with its dates | Joined | The agreement's rate table, by route and by date |
| For each row: whether the statement's rate is one of them, held for the whole period, or an earlier rate a later one replaced, with a sentence | Computed | A comparison of the statement's rate with each rate of the period |
| For each row: the operator's own volume of the route in the period | Joined, then Computed | The own traffic records by route and day, summed over the days of the period |
| For each row: the own volume and amount under each rate, with its dates, and the own amount in all | Computed | The days of each rate's span summed and priced at that rate, to the cent |
| For each row: the difference in volume and in amount, and the amount as a percentage of the own amount with its working | Computed | The statement less the own records, and a division to two decimals, a half rounded up |
| For each row: whether the two sides are the same | Computed | Volume, rate and amount compared |
| For each row: whether it is within tolerance, the tolerance, and a sentence | Computed | The exact percentage before rounding set beside the agreement's tolerance. Exactly on the tolerance is within |
| For each row: the own volume on the day before and the day after the period | Joined | The own traffic records of the route on those two days |
| For each row: whether one of those days equals the difference in volume, and the partner's other statement that covers that day with a row for the route | Joined, then Computed | A comparison, then the agreement's other statements by period and route |
| For each row: `declared_twice_with`, another row with the same route, volume and amount | Computed | A comparison of the statement's rows |
| For each row: `counted_under_row`, for a later row of a route whose own records are set against its first row | Computed | The first row of each route on the statement |
| For a route with no own record or a row counted under another: the whole row as the difference, the percentage and tolerance cannot be told | Computed | The rules above, applied to a row with nothing to set against it |
| The totals: the rows re-added, the stated total, the difference, whether they agree, with a sentence | Computed | A sum of the rows and a comparison |
| The operator's own total, the rows less the own, the stated total less the own | Computed | A sum of the own amounts and two differences |
| The rows that agree, are within, are over and cannot be told, in lists and in words | Computed | Over the marks of each row |
| The measure's sentence | Computed | Over the parts above. It names no cause |

## What the agent takes as given

The agent adds up nothing. The own volumes and amounts, every difference and percentage, whether each row is the same on both sides or within tolerance, the rates of the period and whether the statement's rate is an earlier one, the day at the edges that equals a difference and the statement that carried it, a row declared twice, a route with no record, and the totals are the system's. A code step marks every row and chooses its likely cause only from those facts, and copies the system's sentences into the rows and the reply. The one reading left to the model is whether the cover note says the amounts were converted from another currency. Your layer returns the same figures and matches. Where you do not return the sentences, change the code steps that check the answer and write the reply to build them from the figures.

## What the save refuses

`save_settlement_differences` stores nothing and answers with a reason when:

- the system holds no such statement;
- a mark, a cause or the totals mark is not one of the fixed choices;
- a row of the statement is left out or given twice, or a row number is not a row of the statement;
- a row's mark is not the one the system's measure gives: declared twice for a row counted under an earlier row, no own record for a route with no record, agrees for a row the same on both sides, within tolerance for a row within, differs for any other;
- a cause does not go with its mark: a row that agrees has no cause, a row within tolerance has none or a currency rounding, declared twice and no record of the route each go with their own mark, a row that differs has the earlier rate, a day counted in both periods, or the records show no cause;
- the earlier rate is given where the statement's rate is not an earlier rate of the period by the measure;
- a day counted in both periods is given where no day at the edges of the period equals the difference;
- the totals mark says the opposite of the system's totals;
- the proposal is not the next step the measure calls for, with its row numbers and figures: settle the stated total first where the totals disagree; otherwise ask the partner for the records behind the rows with no own record; otherwise look into the rows that differ with no cause in the records; otherwise read the rows that differ or are declared twice and decide what is disputed; otherwise nothing to act on.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each set of differences on the statement, with who wrote it, a time and a version number, and keeps earlier versions. It adds to each row the route, the statement's side, the own records and the difference as its sentences give them, and whether the row is within tolerance, and adds the totals as it gives them. It raises no dispute, changes no status, pays nothing and writes nothing to the partner. Choose where drafts live in your estate: a table beside the settlement statements, keyed by the statement. A person reads them with `list_settlement_differences`, given the statement, which also lists the disputes raised on it. No step waits for approval. A dispute is raised only by a named settlement analyst with `raise_settlement_dispute`, which the agent does not hold.

## What reaches the model

One step calls the model. It is given the statement's id, the partner's name and the cover note as the partner wrote it. The rows, the measure, the agreement's rates, the own records and the totals are not sent. The cover note is a partner operator's business text. In the simulated operator no note names a person.

## The largest piece of work

A settlement reconciliation service: summing the operator's own traffic records of each route day by day over the statement's period, splitting them by the dates of each rate of the agreement and pricing them to the cent, working out each difference and its percentage and setting it exactly beside the tolerance, checking the days at the edges of the period against the partner's other statements, finding repeated rows and routes with no record, and re-adding the totals. It needs the agreement's rates held as records by route with their dates, and the own traffic held by route and by day.
