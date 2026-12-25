### Connection applications

The second part of the network system holds five applications for a new electricity connection (NC-8101 to NC-8105, all `awaiting check`) and the connection checklist CL-1 to CL-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 12, New Connection Application Check, works here.

`get_connection_application` gives the whole application in one call. The application as received comes first: the date received, the applicant, the kind of premises, the address, the region, the connection asked (a new connection), the load asked in kVA, the transformer the network planner named to supply it, the documents supplied (each with its checklist item) and what the applicant says. Under `added_by_the_utility` comes what the system worked out: the supplying transformer from the network model with its rating, peak load and headroom (rating less peak load); every usage point the network model holds at the same address, with its service, transformer or zone, meter and whether it is registered for life support; and `checklist_measures`, one for each of CL-1 to CL-6 with a `standing` in the words of the marks, a sentence, a source and the facts it turns on. `standings_sentence` lists the items by standing. `get_connection_checklist` gives the checklist; `list_connection_applications` lists the applications (any-word search).

#### The checklist

| Item | What is checked | How the system judges it | Exactly on the limit |
|---|---|---|---|
| CL-1 | Proof of ownership of the premises, or the owner's written consent | Supplied: met. Not supplied: not met. | - |
| CL-2 | Site plan showing the proposed point of supply | Supplied: met. Not supplied: not met. | - |
| CL-3 | Load schedule giving the maximum load asked in kVA | Supplied with a load: met. Supplied with no load: not stated. Not supplied: not met. | - |
| CL-4 | Electrical contractor's certificate for the installation | Supplied: met. Not supplied: not met. | - |
| CL-5 | The load fits the headroom of the supplying transformer | Headroom is rating less peak load. Load not more than the headroom: met; more: not met, with the kVA over. No transformer or no load: not stated. | A load exactly equal to the headroom fits. |
| CL-6 | The premises is not already connected | An electricity usage point of the network model at the same address (matched word for word, ignoring case and punctuation): disagree. A usage point of another service there is listed and does not count. | - |

#### New Connection Application Check

Table heading `Draft connection check. For the connections engineer. Not issued.`, columns `| # | Check | What the application shows | Source | Mark |`. Marks: `met`, `not met`, `not stated`, `disagree`. Proposals: `for the connections engineer, complete` (every check met); `for the connections engineer, a network study is needed` (the documents in place, the load over the headroom); `back to the applicant` (a document missing, or the application and the model disagree).

| Application | For | What is in the records | Right answer |
|---|---|---|---|
| NC-8101 | Every check met. | Edda Marrin, a house at 52 Orchard Gate, Tallowby, received 24 Nov 2026. 15 kVA from TX-651 (rated 315 kVA, peak load 166 kVA). All four documents. | CL-1 to CL-6 all `met`. CL-5: "TX-651 at Orchard Gate is rated 315 kVA with a peak load of 166 kVA, so its headroom is 149 kVA. The load asked, 15 kVA, fits, with 134 kVA of headroom left." CL-6: no electricity usage point at the address. Proposal: `for the connections engineer, complete`. |
| NC-8102 | A load over the headroom. | Harbourline Charging Ltd, an electric vehicle charging hub at Chandlers Walk car park, Port Ilvane, received 21 Nov 2026. 250 kVA from TX-612 (rated 315 kVA, peak load 235 kVA). All four documents (CL-1 is the car park owner's written consent). | CL-5 `not met` with the system's figures: "TX-612 at Chandlers Walk is rated 315 kVA with a peak load of 235 kVA, so its headroom is 80 kVA. The load asked, 250 kVA, is more than the headroom by 170 kVA." Every other item `met`. Proposal: `for the connections engineer, a network study is needed`. |
| NC-8103 | A document missing. | Weir Lane Provisions, a shop at 14 Weir Lane, Marlow Reach, received 26 Nov 2026. 40 kVA from TX-633 (headroom 125 kVA). No electrical contractor's certificate. | CL-4 `not met`: "NC-8103 does not hold the electrical contractor's certificate for the installation." CL-5 `met` (85 kVA of headroom left); every other item `met`. Proposal: `back to the applicant`. |
| NC-8104 | The application and the model disagree. | Corin Ashdale, a house at 11 Brook End, Tallowby, received 27 Nov 2026. 20 kVA from TX-653 (headroom 114 kVA). All four documents. The applicant says the house has no electricity supply. | CL-6 `disagree`: "NC-8104 asks for a new connection at 11 Brook End, Tallowby, and the network model already holds the electricity usage point UP-4116 on TX-653 with meter MTR-5116 at that address. The model also holds UP-4127, a water usage point, at the address; a usage point of another service does not count." Every other item `met`. Proposal: `back to the applicant`. |
| NC-8105 | Exactly on the limit. | Brook End Joinery, a workshop at Unit 3, Brook End Yard, Tallowby, received 28 Nov 2026. 114 kVA from TX-653 (rated 315 kVA, peak load 201 kVA). All four documents. | CL-5 `met`: "TX-653 at Brook End is rated 315 kVA with a peak load of 201 kVA, so its headroom is 114 kVA. The load asked, 114 kVA, is exactly the headroom, and a load exactly equal to the headroom fits." Every item `met`. Proposal: `for the connections engineer, complete`. |
| NC-8199 | An application the system does not hold. | - | 404: "No connection application with id NC-8199. The network system holds no connection application with that id. Nothing else was looked up and nothing was saved." The set reply, and nothing more is read. |

#### Refusals

- A mark or a proposal that is not one of the words above, or a check with no row: 422, nothing saved. An application not held: 404, nothing saved.

#### Things to know

- A check is a draft (`save_connection_check`) with earlier versions kept; `list_connection_checks` lists them. Nothing approves a connection, quotes a charge, changes the application's status or changes the network model. The network system's other draft is the loss review of a month's water balance.
- The headroom is measured against the transformer's recorded peak load alone. Other applications not yet connected are not taken off it: NC-8104 and NC-8105 both name TX-653, and each is measured against 114 kVA.
- The address match is word for word. 11 Brook End matches UP-4116 and UP-4127; Unit 3, Brook End Yard matches nothing.
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates (a house at 6 Tallowby Down, 12 kVA from TX-652, every check met; a bakery at 3 Lockgate, 60 kVA from TX-632, no site plan; a boat repair shed at Saltings Road slipway, 45 kVA from TX-641, every check met).
