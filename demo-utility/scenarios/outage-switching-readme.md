## Table row (the switching part of the outage system; add its count to the outage row)

| outage (switching plans) | /outage | Switching plans with their steps, permit, customers off supply, life-support customers named, author and checker; the switching rules SR-1 to SR-8 with the authorised persons | 5 (get_switching_rules, list_switching_plans, get_switching_plan, list_switching_reviews, save_switching_review) |

## Things to know

- The read of a switching plan measures all eight rules: devices not in the network model (SR-1), isolation points without an earth and earth steps after the permit step (SR-2), the skills of the permit holder's crew in the asset register (SR-3), the closing order against the reverse of the opening order (SR-4), the plan's count of customers off against the model's (SR-5, only exactly equal figures meet it; different figures stand as disagree), the life-support usage points off supply that the plan does not name with a backup (SR-6), a planned outage under the plan that covers the window (SR-7, an outage exactly the length of the window covers it), and the checker against the author and the authorised persons (SR-8).
- The rules cover the electricity network only. A gas or water plan (SWP-8003) gets "rules silent" for every rule, with the system's sentence.
- A plan's steps are records of the outage system. Nothing in a plan, its read or its review changes the network model, which keeps only each device's normal state.
- A review is a draft of eight rows, one per rule, stored in rule order; a rule left out or given twice is refused with 422 and names the rules. No operation approves a plan, issues a permit or operates a device.
- Arrivals: `switching-plan` adds SWP-8051 onwards from three rotating templates. Each names no planned outage yet, so SR-7 is not met and every other rule is met.

## Where the built service differs from utilities/spec/01-outage-and-field.md

- Reads of agent 3: the service also has `list_switching_plans` (any-word search). Corrected sentence: "**Reads.** `get_switching_plan` (and `list_switching_plans` to find a plan): ..."
- SWP-8001: the plan replaces the tap changer contacts of TX-624 and its outage is OUT-7009. Corrected row: "| SWP-8001 | Work on TX-624 through SEC-1214, day -8, 09:00 to 12:00, under the planned outage OUT-7009. 88 customers; every rule met | All eight met. Proposal: complete |"
- SWP-8002: the plan has a second isolation point and the earths cover both. Corrected row: "| SWP-8002 | TX-641 through FUS-1121 and LV-6411 (OUT-7005). The earth is step 5, after the permit at step 4. LV-6411 is not in the model. UP-4112 is not named | SR-1, SR-2 and SR-6 not met, each with the system's sentence; SR-3, SR-4, SR-5 (38 and 38), SR-7 and SR-8 met. Proposal: back to the planner |"
- SWP-8003: the plan holds supply through the governor's bypass and names no planned outage; every rule stands as rules silent, SR-3 included although its permit holder's crew (CRW-25) holds no high voltage switching. Corrected row: "| SWP-8003 | Maintenance of gas governor GOV-902, supply held through the bypass, no planned outage | Every rule rules silent: the switching rules cover the electricity network. Proposal: the rules do not cover it |"
- SR-6 when no life-support customer is behind the isolation points: the rule asks for nothing and is met (SWP-8001, SWP-8004). Add to the rules: "SR-6 is met when no life-support customer is off supply."
- SR-8: the authorised persons are listed on the rule itself (Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane, Ruben Askely). Add: "SR-8 lists the authorised persons."
