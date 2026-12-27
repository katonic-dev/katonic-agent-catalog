## Control testing system (system: controls)

The control testing system: the control library, each control with its owner and how often it runs. Each part an agent reads sits beside these, with its own section below.

### Controls

| What | Ids | Notes |
|---|---|---|
| Controls | RXC-1 to RXC-17 | RXC-1 Three-way match before a supplier invoice is paid; RXC-2 Call-back before a supplier's bank details change; RXC-3 Quarterly access review of the finance system; RXC-4 Monthly bank reconciliation; RXC-5 Second approval of a journal over the limit; RXC-6 Leaver's accounts disabled by the last working day; RXC-7 Final inspection before a batch is dispatched; RXC-8 Forklift licences checked; RXC-9 Restore test of the finance system backup; RXC-10 Price change approved before it takes effect; RXC-11 Due diligence before a new supplier's first order; RXC-12 Payroll changes checked by a second person; RXC-13 Press guards checked at the start of each shift; RXC-14 Planned maintenance of the presses; RXC-15 Stock count of the high-value lines; RXC-16 Review of key suppliers' delivery performance; RXC-17 Conflict declaration by each member of a tender panel |

- `get_control` with `RXC-1` gives Three-way match before a supplier invoice is paid.
- `get_control` with `RXC-999` answers 404: "No control with id RXC-999. The controls are RXC-1 to RXC-17."
