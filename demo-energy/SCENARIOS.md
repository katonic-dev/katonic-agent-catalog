# Scenarios: the cases and their right answers

Varrowby Energy is simulated, and so is every person, permit, asset, change, well, partner, cargo, contractor, incident, fuel site and record below.

This page lists every case the simulated company holds, what each is for, and the right answer with its figures as the service gives them. The tests in `tests/` prove every answer on this page against the running service. An agent's tests are written from this page, and a person reading it alone can mark an agent's work.

The right answers are written for the company date **2026-11-30** (`ENERGY_TODAY=2026-11-30`). The company has a pinned date and no clock. A date in the data is a day counted from the company date. Every count of days, volume, percentage and amount on this page is a figure the service returns. No agent works one out.

Sections: [operations](#operations-system-operations).

## Operations (system: operations)

Control of work and management of change on the Tolland Alpha installation, an offshore production platform of the simulated company in the Tolland Deep field.

### The people

Eleven people, PER-3001 to PER-3011, each with a role and the competences they hold with an expiry date. A competence is in date on its expiry date.

| Person | Role | Competences on 30 Nov 2026 |
|---|---|---|
| PER-3001 Aled Morrow | mechanical technician | performing authority, in date |
| PER-3002 Ines Callard | production supervisor | area authority and performing authority, in date |
| PER-3003 Tomas Reddle | instrument technician | performing authority, expires 2 Dec 2026 |
| PER-3004 Brid Hanlow | safety technician | gas tester, expires 1 Dec 2026 |
| PER-3005 Kaito Fenn | electrical technician | performing authority, in date |
| PER-3006 Marit Osgood | operations technician | gas tester, expired 26 Nov 2026; performing authority, in date |
| PER-3007 Dov Prentiss | diving supervisor | performing authority, in date |
| PER-3008 to PER-3011 | process safety engineer, asset manager, technical authority, discipline engineer | none held |

### The rules

The control of work rules CW-1 to CW-6 and the management of change procedure MC-1 to MC-6 are read with `get_control_of_work_rules` and `get_change_procedure`.
