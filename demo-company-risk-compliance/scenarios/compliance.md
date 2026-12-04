## Compliance system (system: compliance)

The compliance system: the business lines of the company's profile, each with its entity and its owner. Each part an agent reads sits beside these, with its own section below.

### Business lines

| What | Ids | Notes |
|---|---|---|
| Business lines | RXB-1 to RXB-4 | RXB-1 Metal fittings manufacturing; RXB-2 Warehousing and road delivery; RXB-3 Installation and field maintenance; RXB-4 Trade sales and key accounts |

- `get_business_line` with `RXB-1` gives Metal fittings manufacturing.
- `get_business_line` with `RXB-999` answers 404: "No business line with id RXB-999. The business lines are RXB-1 to RXB-4."
