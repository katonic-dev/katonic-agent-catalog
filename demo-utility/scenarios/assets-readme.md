## Table row

| assets | /assets | The asset register of poles with their condition, the crews with their depot and skills, the materials with the stock at each depot, and the work orders with their asset, crew, materials, switching plan and outage worked out | 10 |

## Things to know

- The asset register holds the poles (PL-3301 to PL-3312). Transformers, switchgear, water mains and gas governors are read from the network model and a meter from the meter system, never copied. An id held nowhere gets the system's sentence that the register holds no such asset, and the work order and the register disagree (WO-9004, PL-3399).
- The read of a work order works out the skills the work needs that the crew lacks, each material's shortfall at the crew's depot (never below 0; stock equal to the need leaves none short), whether the work needs the network made dead and names no switching plan, the earlier work orders on the same asset, and the outage it came from. `points_worked_out` gives each point a standing in the words of the summary's marks.
- WO-9010 (completed meter exchange at UP-4116, MTR-5116 removed, MTR-5199 fitted) gives what the meter system holds for each meter: it keeps MTR-5116 on UP-4116 and holds no MTR-5199, on purpose.
- A summary is a draft and schedules nothing. No operation moves stock between depots.
- `schedule_work_order` is a change for a named work planner: a crew and a working day, from the utility date to 365 days after it. The asset, crew skills, materials and switching plan points must be ready for that crew, a switching plan must be approved and cover the day, and a crew has one work order a day. The materials are reserved at the crew's depot and count as taken for every other work order.
- Arrivals: `work-order` adds WO-9051 onwards from three rotating templates, each with every point ready. `material-delivery` puts one MAT-14 in stock at Marlow Reach, which makes WO-9003 ready.
