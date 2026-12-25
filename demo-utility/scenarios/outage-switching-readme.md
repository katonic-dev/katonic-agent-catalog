## Table row (the switching part of the outage system; add its count to the outage row)

| outage (switching plans) | /outage | Switching plans with their steps, permit, customers off supply, life-support customers named, author and checker; the switching rules SR-1 to SR-8 with the authorised persons | 7 (get_switching_rules, list_switching_plans, get_switching_plan, list_switching_reviews, save_switching_review, decide_switching_plan, schedule_planned_outage) |

## Things to know

- The read of a switching plan measures all eight rules: devices not in the network model (SR-1), isolation points without an earth and earth steps after the permit step (SR-2), the skills of the permit holder's crew in the asset register (SR-3), the closing order against the reverse of the opening order (SR-4), the plan's count of customers off against the model's (SR-5, only exactly equal figures meet it; different figures stand as disagree), the life-support usage points off supply that the plan does not name with a backup (SR-6), a planned outage under the plan that covers the window (SR-7, an outage exactly the length of the window covers it), and the checker against the author and the authorised persons (SR-8).
- The rules cover the electricity network only. A gas or water plan (SWP-8003) gets "rules silent" for every rule, with the system's sentence.
- A plan's steps are records of the outage system. Nothing in a plan, its read, its review or its decision changes the network model, which keeps only each device's normal state.
- A review is a draft of eight rows, one per rule, stored in rule order; a rule left out or given twice is refused with 422 and names the rules. A review approves nothing, and no operation issues a permit or operates a device.
- `decide_switching_plan` is a change for a named control engineer who is not on the plan, or for the control manager with grounds where the rules are silent. A plan is approved only when each of SR-1 to SR-8 is met, and is decided once.
- `schedule_planned_outage` is a change for a named switching planner or control engineer. It puts the planned outage of SR-7 on file, with the plan's window and the network model's customers, while the notice term of NR-1 can still be kept.
- Arrivals: `switching-plan` adds SWP-8051 onwards from three rotating templates. Each names no planned outage yet, so SR-7 is not met and every other rule is met.
