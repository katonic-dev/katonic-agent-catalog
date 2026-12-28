## Third-party risk system (system: thirdparty)

The third-party risk system: the register of third parties, each with its tier and its relationship owner. Each part an agent reads sits beside these, with its own section below.

### Third parties

| What | Ids | Notes |
|---|---|---|
| Third parties | RXV-1 to RXV-8 | RXV-1 Corvane Coil Supplies; RXV-2 Pellworth Payroll Bureau; RXV-3 Hallcombe Data Centres; RXV-4 Brindlecombe Haulage; RXV-5 Ostrey Office Cleaning; RXV-6 Quarrel Bay Galvanising; RXV-7 Oxmere Lift Servicing; RXV-8 Thornwick Field Systems |

- `get_third_party` with `RXV-1` gives Corvane Coil Supplies.
- `get_third_party` with `RXV-999` answers 404: "No third party with id RXV-999. The third parties are RXV-1 to RXV-8."
