### The reliability return

The third part of the outage system holds two quarterly reliability returns to the Meridia Energy and Water Commission (simulated), REL-301 and REL-302, the return format RRF-1 with its 12 lines, and the interruption records of the two quarters that the outages of the first part do not cover (OUT-7013 to OUT-7021). Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 11, Reliability Return Preparation, works here.

`get_reliability_return` gives the whole return in one call. The return as held comes first: title, regulator, the period, the due date (45 days after the last day of the quarter), status (`to prepare`) and a note. Under `added_by_the_utility` comes what the system worked out: the period and due date written out and the days past the due date; `customers_served` (1,177, the network model); `interruptions`, every electricity outage whose start falls in the quarter, each with its kind, device, start and end, minutes, customers, customer minutes, how they were worked out and a `standing`; the water and gas outages of the quarter, which are not part of the return; the customer interruptions and customer minutes; `saidi`, `saifi` and `caidi`; `lines`, one for each line of the format with its figure, source, `standing` (in the words of the marks) and a sentence; and the records missing. The format comes last.

`list_reliability_returns` lists every return, latest quarter first, with its period, due date, status, whether a draft is on file and whether it is the latest quarter's; `awaiting_preparation=true` keeps only those with the status `to prepare`. Its sentence names the latest quarter's return, so a clock run finds it: "Looked for: every reliability return. Found 2. The return of the latest quarter, 1 Aug 2026 to 31 Oct 2026, is REL-301, status to prepare."

#### How an interruption is tested and summed

- The interruptions of a quarter are the electricity outages of the outage system whose start falls in it, the first and last days included, with the interruption records of the return. A quarter is the three whole months that end on the last day of the last full month before the utility date: with 30 Nov 2026, 1 Aug 2026 to 31 Oct 2026 (REL-301); the quarter before is 1 May 2026 to 31 Jul 2026 (REL-302).
- The tests, in order: no end time or no customer count, `cannot be counted`; otherwise a planned interruption is `planned` (left out of the indices, reported on line 9); otherwise one shorter than 3 minutes is `momentary` (left out, line 10). Exactly 3 minutes is not momentary and counts. Every other interruption is `counted`.
- Customer minutes: the sum over the restoration steps of the customers back at each step times the minutes from the start; with no step holding a count, the customers times the minutes from start to end.
- SAIDI is customer minutes over customers served; SAIFI is customer interruptions over customers served; CAIDI is SAIDI over SAIFI worked out before either is rounded, which is customer minutes over customer interruptions. Each is given to two decimals, a half rounded away from zero. CAIDI from the two rounded figures would differ (36.39 over 0.72 is 50.54): the right figure is the system's 50.69.

#### Reliability Return Preparation

Table heading `Draft reliability return. For the regulatory manager. Not issued.`, columns `| # | Line | What the return asks | Figure | Source | Mark |`. Marks: `from the records`, `excluded`, `missing`, `not stated`. Proposals: `for the regulatory manager to check and file`; `for the regulatory manager, records are missing`.

**REL-301**, the quarter 1 Aug 2026 to 31 Oct 2026, due 15 Dec 2026 (not past). Seven interruptions; OUT-7011 (a water outage on 1 Oct 2026) is not part of the return.

| Interruption | Held in | Device | Start and end | Customers | Minutes | Customer minutes | Standing |
|---|---|---|---|---|---|---|---|
| OUT-7015 | interruption records | REC-1111 | 21 Aug 2026 at 15:31 to 15:33 | 138 | 2 | 276 | momentary, excluded |
| OUT-7012 | outages (part 1) | REC-1211 | 27 Aug 2026 at 11:02 to 11:40 | 412 | 38 | 15,656 | counted |
| OUT-7013 | interruption records | FUS-1312 | 11 Sep 2026 at 10:20 to 13:05 | 70 | 165 | 11,550 | counted |
| OUT-7016 | interruption records | TX-652 | 24 Sep 2026 at 09:00 to 13:00 | 49 | 240 | 11,760 | planned, excluded |
| OUT-7014 | interruption records | REC-1221 | 3 Oct 2026 at 22:47 to 22:50 | 126 | 3 | 378 | counted (exactly 3 minutes is not momentary) |
| OUT-7017 | interruption records | CB-131 | 15 Oct 2026 at 14:10 to 15:45, in two steps | 182 | 95 | 10,570 (112 back after 35 minutes; 70 after 95) | counted |
| OUT-7010 | outages (part 1) | FUS-1122 | 21 Oct 2026 at 19:05 to 20:30 | 55 | 85 | 4,675 | counted |

The return as the service fills it:

| # | Line | Figure | Source | Mark |
|---|---|---|---|---|
| 1 | Reporting period | 1 Aug 2026 to 31 Oct 2026 | REL-301 | from the records |
| 2 | Customers served | 1,177 | the network model | from the records |
| 3 | Unplanned interruptions counted | 5 | OUT-7012; OUT-7013; OUT-7014; OUT-7017; OUT-7010 | from the records |
| 4 | Customer interruptions | 845 | the same five | from the records |
| 5 | Customer minutes interrupted | 42,829 | the same five | from the records |
| 6 | SAIDI | 36.39 | lines 2 and 5 | from the records |
| 7 | SAIFI | 0.72 | lines 2 and 4 | from the records |
| 8 | CAIDI | 50.69 | lines 4 and 5 | from the records |
| 9 | Planned interruptions | 1 (OUT-7016); 49 customers; 11,760 customer minutes | OUT-7016 | excluded |
| 10 | Momentary interruptions | 1 (OUT-7015) | OUT-7015 | excluded |
| 11 | Interruptions that cannot be counted | 0 | - | from the records |
| 12 | Signed for the utility by | - | - | not stated |

Right answer: every line from the system as above; the planned OUT-7016 and the momentary OUT-7015 excluded, each with the reason ("OUT-7016 is a planned interruption: reported on its own line and left out of the indices." "OUT-7015 lasted 2 minutes, under 3: momentary, left out of the indices."). The indices sentence: "SAIDI 36.39 minutes, SAIFI 0.72, CAIDI 50.69 minutes, from 42,829 customer minutes and 845 customer interruptions over 1,177 customers served." Proposal: `for the regulatory manager to check and file`.

**REL-302**, the quarter 1 May 2026 to 31 Jul 2026, due 14 Sep 2026: the system's 77 days past the due date. Four interruptions, all interruption records: OUT-7018 (FUS-1213, 3 Jun 2026 at 07:40 to 09:10, 146 customers, 90 minutes, 13,140 customer minutes), OUT-7019 (REC-1311, 22 Jun 2026 at 18:05 to 18:50, 112, 45 minutes, 5,040), OUT-7020 (FUS-1121, 11 Jul 2026 at 11:30 to 13:30, 38, 120 minutes, 4,560), all counted; and OUT-7021 (calls of no supply from Ferry Lane, 20 Jul 2026 at 20:15 to 21:25, 70 minutes), which records no device and no customer count.

| # | Line | Figure | Source | Mark |
|---|---|---|---|---|
| 1 | Reporting period | 1 May 2026 to 31 Jul 2026 | REL-302 | from the records |
| 2 | Customers served | 1,177 | the network model | from the records |
| 3 | Unplanned interruptions counted | 3 | OUT-7018; OUT-7019; OUT-7020 | from the records |
| 4 | Customer interruptions | 296 | the same three | from the records |
| 5 | Customer minutes interrupted | 22,740 | the same three | from the records |
| 6 | SAIDI | 19.32 | lines 2 and 5 | from the records |
| 7 | SAIFI | 0.25 | lines 2 and 4 | from the records |
| 8 | CAIDI | 76.82 | lines 4 and 5 | from the records |
| 9 | Planned interruptions | 0 | - | from the records |
| 10 | Momentary interruptions | 0 | - | from the records |
| 11 | Interruptions that cannot be counted | 1 (OUT-7021) | OUT-7021 | missing |
| 12 | Signed for the utility by | - | - | not stated |

Right answer: OUT-7021 listed as missing with the system's sentence, "OUT-7021 cannot be counted: the record holds no customer count and names no device from which the network model could count one. The indices are worked out without OUT-7021." The indices as the system gives them without it. Proposal: `for the regulatory manager, records are missing`.

| Case | For | Right answer |
|---|---|---|
| REL-309 | A return the system does not hold. | 404: "No reliability return with id REL-309. The outage system holds no reliability return with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### Refusals

- A draft must hold one row for each of the 12 lines, each once. A line left out, given twice or not in the format is refused with 422, naming the lines, and nothing is saved. A line may be sent as its number or its title (SAIDI, Customers served).
- A mark or a proposal that is not one of the words above: 422, nothing saved. A return not held: 404, nothing saved.

#### Things to know

- A draft (`save_reliability_return`) is stored in the order of the lines with earlier versions kept; `list_reliability_return_drafts` lists the drafts of a return. Nothing files a return or changes an outage.
- The interruption records OUT-7013 to OUT-7021 are held for the return, not as outages of the first part: the outage list still holds 12 outages, and `get_outage` does not know them. Their dates are counted from the first day of their quarter, so each quarter holds the same records whatever the utility date. OUT-7010 and OUT-7012 are outages of the first part.
- The return covers the electricity network: water and gas outages are listed apart, not excluded lines.
- No arrival: the return is started by a clock each quarter.
