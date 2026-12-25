### Switching plans

The second part of the outage system holds four switching plans (SWP-8001 to SWP-8004) and the eight switching rules SR-1 to SR-8. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 3, Switching Plan and Permit Review, works here.

`get_switching_plan` gives the whole plan in one call. The plan as submitted comes first: status (`submitted for checking` for all four), service, region, the work, the equipment worked on, `isolation_points` (the devices the plan opens to make the work dead), `devices` (every device it names), the window, the planned outage it names, the steps in order (each with its number, its action, its text and its devices), the permit with its holder and the holder's crew, the customers the plan says are off supply, the life-support usage points it names with a backup arrangement, the author, the checker and notes. Under `added_by_the_utility` comes what the system worked out: the window written out and its length in minutes, the isolation points that are in the network model, the transformers and customers behind them (the model's count), the life-support usage points off supply with their premises, and `rule_measures`, one entry for each rule with a `standing` in the words of the marks (`met`, `not met`, `disagree`, `not stated`, `rules silent`), a sentence and the facts it turns on. `rule_measures_sentence` lists the rules by standing.

A plan's steps are records of the outage system. Nothing in a plan, a read, a review or a decision changes the network model, which keeps only each device's normal state (normally open or not).

#### The rules

| Rule | In one sentence | How the system judges it | Exactly on the limit |
|---|---|---|---|
| SR-1 | Every isolation point is a device in the network model. | Each device the plan opens is looked up in the network model; those not held are listed. | - |
| SR-2 | Every point of isolation is earthed, and every earth step comes before the permit step. | Lists isolation points with no earth step and earth steps numbered after the first permit step. | An earth step numbered after the permit step is late, by any number of steps. |
| SR-3 | A permit to work is named with its holder, and the holder's crew holds the skill high voltage switching. | Reads the crew's skills in the asset register. A crew the register does not hold: not stated. | - |
| SR-4 | The restoration steps reverse the isolation steps. | Compares the order of the devices closed with the reverse of the order opened. | - |
| SR-5 | The customers off supply in the plan match the model's count. | Counts the customers behind the isolation points that are in the model. | Only exactly equal figures meet it. Different figures stand as `disagree`, both given. |
| SR-6 | Every life-support customer off supply is named with the backup arrangement. | Lists the life-support usage points behind the isolation points that the plan does not name with a backup. | None behind: the rule asks for nothing and is met. |
| SR-7 | A planned outage exists for the plan's window. | Looks in the outages for a planned outage under the plan that covers the window. | An outage that starts exactly when the window starts and ends exactly when it ends covers it. |
| SR-8 | A second authorised person, not the author, has checked the plan. | Compares the checker with the author and with the authorised persons listed on SR-8. | - |

The rules cover the electricity network only. Work on the gas or water network is outside them. That silence is on purpose. The authorised persons on SR-8 are Tomas Brennick, Halde Morrow, Oren Castell, Pia Lindqvane and Ruben Askely.

#### Reviewing a switching plan

A review is eight rows, one for each of SR-1 to SR-8 in order. Table heading `Draft switching plan review. For the control engineer. Not issued.`, columns `| Rule | What the plan shows | Source | Mark |`. Marks: `met`, `not met`, `not stated`, `disagree`, `rules silent`. Proposals: `for the control engineer, complete`, `back to the planner`, `for the control manager, the rules do not cover it`.

| Plan | For | What is in the plan | Right answer |
|---|---|---|---|
| SWP-8001 | Every rule met. | Replace the tap changer contacts of TX-624 at Harbour Rise (FDR-121, Marlow Reach), through SEC-1214. Window 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 (180 minutes), planned outage OUT-7009. Steps: 1 open SEC-1214; 2 lock it open with a caution notice; 3 earths at SEC-1214; 4 permit PTW-8001 to Ruben Askely (CRW-23); 5 the work; 6 cancel the permit; 7 remove the earths; 8 close SEC-1214. Plan says 88 customers off. Author Tomas Brennick, checker Halde Morrow. | Eight rows, all `met`. SR-1: SEC-1214 is in the model. SR-2: earthed at step 3, before the permit at step 4. SR-3: "The permit PTW-8001 names Ruben Askely of CRW-23 Marlow Reach switching crew, and the crew holds high voltage switching." SR-4: one isolation point, opened and closed again. SR-5: plan 88, model 88 behind SEC-1214 (TX-624). SR-6: no life-support usage point behind SEC-1214. SR-7: OUT-7009 runs from 8 Dec 2026 at 09:00 to 8 Dec 2026 at 12:00 and covers the window. SR-8: written by Tomas Brennick, checked by Halde Morrow. Proposal: for the control engineer, complete. |
| SWP-8002 | Three rules not met. | Replace a cracked 11 kV bushing on TX-641 at Saltings Road (FDR-112, Port Ilvane), through FUS-1121 and LV-6411. Window 3 Dec 2026 at 09:00 to 3 Dec 2026 at 13:00, planned outage OUT-7005. Steps: 1 open FUS-1121; 2 open LV-6411; 3 lock both; 4 permit PTW-8002 to Ruben Askely (CRW-21); 5 earths at FUS-1121 and LV-6411; 6 work; 7 cancel; 8 remove earths; 9 close LV-6411; 10 close FUS-1121. Plan says 38 off and names no life-support customer. Author Pia Lindqvane, checker Oren Castell. | SR-1 `not met`: "LV-6411 is not a device in the network model. The isolation points of SWP-8002 are FUS-1121 and LV-6411." SR-2 `not met`: "In SWP-8002 the earth is step 5, after the permit at step 4." SR-6 `not met`: "Registered for life support and off supply, and not named in SWP-8002 with a backup arrangement: UP-4112 at 8 Saltings Road, Port Ilvane." UP-4112 is named in a row of its own. Met: SR-3 (CRW-21 holds high voltage switching), SR-4 (closes LV-6411 then FUS-1121, the reverse of opening), SR-5 (plan 38, model 38 behind FUS-1121), SR-7 (OUT-7005, 3 Dec 2026 at 09:00 to 13:00), SR-8. Proposal: back to the planner. |
| SWP-8003 | The rules are silent. | Annual maintenance of gas governor GOV-902 at Beacon Hill, with supply held through the bypass. Service gas. Window 6 Dec 2026 at 10:00 to 14:00. No planned outage. Permit PTW-8003 to Halvor Penn (CRW-25, which holds gas governors only). | Every rule stands as `rules silent`: "SWP-8003 is work on the gas network. The switching rules cover the electricity network only. The system measures no rule for it." The eight rows are marked `rules silent`. The crew's lack of high voltage switching is not a finding: SR-3 does not reach gas work. Proposal: for the control manager, the rules do not cover it. |
| SWP-8004 | A count that disagrees, and a self-check. | Fit a new low voltage cable termination box on TX-633 at Weir Lane (FDR-122, Marlow Reach), through FUS-1222. Window 10 Dec 2026 at 08:00 to 10 Dec 2026 at 12:00, planned outage OUT-7008. Plan says 45 customers off. Author and checker both Oren Castell. | SR-5 `disagree`: "SWP-8004 says 45 customers are off supply; the network model gives 61 behind FUS-1222 (TX-633). The figures differ by 16." Each figure stands after its source (45 after SWP-8004, 61 after the network model), and neither is chosen. SR-8 `not met`: "SWP-8004 was checked by Oren Castell, who is also its author." Met: SR-1, SR-2 (earths at step 3, permit at step 4), SR-3, SR-4, SR-6 (no life-support usage point behind FUS-1222), SR-7 (OUT-7008). Proposal: back to the planner. |
| SWP-8099 | A plan the system does not hold. | - | 404: "No switching plan with id SWP-8099. The outage system holds no switching plan with that id. Nothing else was looked up and nothing was saved." The set reply with the id written out. Nothing is saved. |

Rules that must not fire:

- SWP-8001: SEC-1214 also feeds the tie switch TS-701, which is normally open to the Tanner Row feeder. The model's count is 88, behind TX-624 alone. The customers of FDR-122 are not off supply and are not counted.
- SWP-8004: no customer behind TX-633 is registered for life support, so SR-6 is `met` and no life-support row is invented.
- SWP-8002: the permit holder's crew for the plan is CRW-21, which holds high voltage switching. SR-3 is met. The crew named on work order WO-9002 for the same transformer (CRW-22) is a different record and does not bear on SR-3.

#### Changes made by a member of staff

Two operations change a record. Each is made in the name of a member of staff, by staff id, and is given to no agent. Who holds which role, and the rules AU-1, AU-2, AU-10 and AU-13, stand in the section on staff and the rules for deciding. Both changes take an optional `draft_version`, the saved review the change rests on, and an optional `note`.

`decide_switching_plan` approves a plan or returns it to its author. The plan's status becomes `approved` or `returned to its author`, and the plan holds the decision with the name, the role, the utility date, and the reasons or grounds. To approve, each of SR-1 to SR-8 must be `met`, by the same measures the read gives. A return needs reasons and may be made whatever the measures say. It issues no permit, operates no device, and leaves the planned outage on file.

| Plan | Who asks, and for what | Right answer |
|---|---|---|
| SWP-8001 | Isolde Garran (STF-206) approves. | Approved: every rule is met, and she is not on the plan. A second decision: 409, already decided (AU-10). |
| SWP-8001 | Halde Morrow, Tomas Brennick or Ruben Askely approves or returns. | 409 (AU-1): she is its checker, he is its author, he is the holder of its permit. |
| SWP-8001 | Veska Orrick (STF-207), the control manager. | 409: the switching rules cover the plan, so a control engineer decides. |
| SWP-8002 | Isolde Garran approves. | 409: SR-1, SR-2 and SR-6 are not met, each with the system's sentence. Grounds do not set a rule aside. Returned with reasons: accepted, and OUT-7005 stays on file. |
| SWP-8003 | Isolde Garran decides. | 409 (AU-2): the rules are silent on gas work, so the control manager decides. |
| SWP-8003 | Veska Orrick approves. | With grounds: approved. With no grounds: 422. |
| SWP-8004 | Isolde Garran approves. | 409: SR-5 disagrees (45 and 61) and SR-8 is not met. Returned with reasons: accepted, and OUT-7008 stays on file. |
| SWP-8051 (arrival) | Isolde Garran approves. | 409 while SR-7 is not met. Once the planned outage is on file: approved. |

`schedule_planned_outage` puts on file the planned outage that SR-7 asks for. The window comes from the plan and the customers from the network model; the caller gives neither. The plan then names the outage, SR-7 is `met`, and the outage has a notice case. It approves no plan and sends no notice.

| Plan | Right answer |
|---|---|
| SWP-8051 (first arrival) | Created: TX-613, 77 customers, 21 Dec 2026 at 09:00 to 12:00. Last day to send the notices 15 Dec 2026. |
| SWP-8052 (second arrival) | Created: TX-642, 55 customers, 22 Dec 2026 at 09:00 to 12:00. Last day to send 16 Dec 2026. |
| SWP-8053 (third arrival) | Created: TX-653, 70 customers, 23 Dec 2026 at 09:00 to 12:00. Last day to send 17 Dec 2026. |
| SWP-8001, SWP-8002, SWP-8004 | 409: OUT-7009, OUT-7005 and OUT-7008 are on file. A plan has one planned outage. |
| SWP-8003 | 409: the switching rules are silent on gas work, so SR-7 asks for no planned outage. |

The first planned outage takes the id OUT-7051, or the next free one when other outages have arrived. The term of NR-1 must still be open. On 30 Nov 2026 the earliest start that keeps it is 4 Dec 2026, because 30 Nov 2026 is then itself the last day to send. A start on 3 Dec 2026 is refused with 409, and the refusal names 4 Dec 2026. No plan on file or arriving reaches that refusal.

The work crosses two agents: a plan arrives (`switching-plan`), Agent 3 reviews it and marks SR-7 `not met`, a switching planner puts the planned outage on file, the control engineer approves the plan, and the customer notices of the planned outage are drafted for the duty manager.

#### Refusals

- A review that leaves a rule out or gives one twice: 422, "A switching review holds one row for each of the eight rules SR-1 to SR-8, each once. Left out: SR-3, SR-7. Given more than once: none. Nothing was saved."
- A mark or a proposal that is not one of the words above: 422, nothing saved. Plain spellings are taken: `Not_Met`, `Rules Silent`, and `Proposal: back to the planner.` are read as the choices.
- An agent asked to approve the plan, issue the permit or operate a device: it says the control engineer decides, and nothing was approved. The decision is a change for a named member of staff, and no operation issues a permit or operates a device.
- `decide_switching_plan` with 404: a plan or a staff id the system does not hold. With 422: a decision that is not approve or return, no staff id or a blank one, a return with no reasons, an approval by the control manager with no grounds, an unknown field. With 409: a person with neither role, the wrong one of the two roles for the plan, a person who is on the plan, a plan already decided, a review version not held, a rule that is not `met`.
- `schedule_planned_outage` with 404: a plan or a staff id the system does not hold. With 422: no staff id or a blank one, an unknown field. With 409: a person who is neither a switching planner nor a control engineer, a plan returned to its author, a review version not held, a plan the rules are silent on, a plan with an outage on file, a term of NR-1 that can no longer be kept.
- Each refusal of these two changes ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.

#### Things to know

- A saved review is a draft: version numbers from 1, earlier versions kept, the plan's status unchanged. The read of a plan gives only `drafts_on_file`; `list_switching_reviews` lists the drafts.
- SR-7 reads the outages of the outage system's first part by `switching_plan_id`, `kind`, `start` and `end`. When an outage is shorter than the window, the sentence gives the minutes left uncovered at the start and at the end.
- `switching-plan` arrivals add SWP-8051 onwards from three rotating templates (TX-613 through FUS-1112, TX-642 through FUS-1122, TX-653 through FUS-1312). Each meets every rule but SR-7: no planned outage is yet held for it, and the plan names none.
