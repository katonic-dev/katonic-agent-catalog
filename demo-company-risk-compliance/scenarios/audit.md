## Internal audit system (system: audit)

The internal audit system: the audit universe, each auditable area with its owner. Each part an agent reads sits beside these, with its own section below.

### Auditable areas

| What | Ids | Notes |
|---|---|---|
| Auditable areas | RXA-1 to RXA-9 | RXA-1 Purchase to pay; RXA-2 Payroll; RXA-3 Inventory and warehouse; RXA-4 IT general controls; RXA-5 Health and safety at the plant; RXA-6 Order to cash; RXA-7 Treasury; RXA-8 Installation projects; RXA-9 Fleet and transport |

- `get_auditable_area` with `RXA-1` gives Purchase to pay.
- `get_auditable_area` with `RXA-999` answers 404: "No auditable area with id RXA-999. The auditable areas are RXA-1 to RXA-9."
