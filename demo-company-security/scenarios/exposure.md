## Exposure management (system: exposure)

Exposure management: the asset inventory, each asset with its product, version, criticality, exposure and owner. Each part an agent reads sits beside these, with its own section below.

### Assets

| What | Ids | Notes |
|---|---|---|
| Assets | SEAS-1 to SEAS-16 | SEAS-1 Remote access gateway; SEAS-2 Customer order portal; SEAS-3 ERP application server; SEAS-4 ERP database server; SEAS-5 Payroll and HR server; SEAS-6 Mail relay; SEAS-7 Northgate file server; SEAS-8 Warehouse scanner hub; SEAS-9 Press line controller; SEAS-10 Backup server; SEAS-11 Company website; SEAS-12 Test laboratory workstation; SEAS-13 Service planning app; SEAS-14 Directory server; SEAS-15 Ferry Row print server; SEAS-16 Sales laptop pool |

- `get_asset` with `SEAS-1` gives Remote access gateway.
- `get_asset` with `SEAS-999` answers 404: "No asset with id SEAS-999. The assets are SEAS-1 to SEAS-16."
