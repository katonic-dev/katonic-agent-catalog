## Risk system (system: risk)

The risk system: the risk units of the company, each with its department and its head. Each part an agent reads sits beside these, with its own section below.

### Risk units

| What | Ids | Notes |
|---|---|---|
| Risk units | RXU-1 to RXU-6 | RXU-1 Production; RXU-2 Warehouse and transport; RXU-3 Installation; RXU-4 Finance; RXU-5 Procurement; RXU-6 Information technology |

- `get_risk_unit` with `RXU-1` gives Production.
- `get_risk_unit` with `RXU-999` answers 404: "No risk unit with id RXU-999. The risk units are RXU-1 to RXU-6."
