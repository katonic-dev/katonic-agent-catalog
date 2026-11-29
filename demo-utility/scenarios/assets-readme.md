## Table row

| assets | /assets | The asset register of poles with their condition, the crews with their depot and skills, the materials with the stock at each depot, and the work orders with their asset, crew, materials, switching plan and outage worked out | 8 |

## Things to know

- The asset register holds the poles (PL-3301 to PL-3312). Transformers, switchgear, water mains and gas governors are read from the network model and a meter from the meter system, never copied. An id held nowhere gets the system's sentence that the register holds no such asset, and the work order and the register disagree (WO-9004, PL-3399).
- The read of a work order works out the skills the work needs that the crew lacks, each material's shortfall at the crew's depot (never below 0; stock equal to the need leaves none short), whether the work needs the network made dead and names no switching plan, the earlier work orders on the same asset, and the outage it came from. `points_worked_out` gives each point a standing in the words of the summary's marks.
- WO-9010 (completed meter exchange at UP-4116, MTR-5116 removed, MTR-5199 fitted) gives what the meter system holds for each meter: it keeps MTR-5116 on UP-4116 and holds no MTR-5199, on purpose.
- A summary is a draft; nothing schedules work, assigns a crew or moves stock.
- Arrivals: `work-order` adds WO-9051 onwards from three rotating templates, each with every point ready.

## Where the built service differs from the spec

- utilities/spec/00-utility-and-rules.md, the systems table: the register does not copy the network's assets. Corrected cell: "The asset register (poles) with condition, read together with the transformers, switchgear, water mains and gas governors of the network model; the crews with their skills; the materials in stock at each depot; work orders."
- utilities/spec/01-outage-and-field.md, agent 5, reads: the service also has `list_work_orders`, `list_crews`, `get_crew`, `get_asset` and `list_materials`. Corrected sentence: "**Reads.** `get_work_order` gives the whole case; `get_asset`, `get_crew` and `list_materials` read one part again."
- WO-9001: the materials are MAT-11 (cross-arm), MAT-12 (insulators) and MAT-18 (binding wire), all in stock at the Marlow Reach depot; the two earlier work orders are WO-9011 and WO-9012. Corrected row: "| WO-9001 | Cross-arm replacement and vegetation clearance at pole PL-3307, raised from OUT-7004. Crew CRW-21 holds overhead lines. Cross-arms, insulators and binding wire in stock. Needs isolation; no switching plan named. Two earlier work orders on PL-3307 (WO-9011, WO-9012) | Crew and materials ready; switching plan not stated (the system's sentence); history worth a look. Proposal: a point to settle first |"
- WO-9003: the 100 mm repair clamp (MAT-14) is out of stock at every depot. Corrected cell: "100 mm repair clamps (MAT-14): none in stock at any depot; short by 1."
- WO-9004: the work is an inspection, so it needs no isolation. Corrected cell: "Inspect and tag pole PL-3399, which the register does not hold."
- WO-9005: the work is a survey from the ground, so it needs no isolation and no material. Corrected cell: "Thermal survey of fuse FUS-1312 and its connections by CRW-26, needs no isolation, all ready."
- Work order statuses are `awaiting planning` and `completed`.
