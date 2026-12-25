### Connection applications

The second part of the network system holds five applications for a new electricity connection (NC-8101 to NC-8105, all `awaiting check` at the start) and the connection checklist CL-1 to CL-6. Every figure below is for the utility date 30 Nov 2026 and is what the service returns. Agent 12, New Connection Application Check, works here.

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

#### The decision, made by a member of staff

`decide_connection_application` approves an application, sends it to a network study or returns it to the applicant. It is a change, made in the name of a connections engineer by staff id, and is given to no agent. Lorne Haskett (STF-215) holds the role; the rules AU-6 and AU-10 stand in the section on staff and the rules for deciding. The status becomes `approved`, `sent to a network study` or `returned to the applicant`, and the application holds the decision with the name, the role, the utility date and the reasons. It takes an optional `draft_version`, the saved check it rests on, and an optional `note`. It connects nothing, quotes no charge and leaves the network model as it is.

- Approve: each of CL-1 to CL-6 is `met`, by the same measures the read gives, and the load fits what approved applications have left of the transformer's headroom. A load exactly equal to what is left fits.
- Network study: the load does not fit the headroom, or does not fit what approved applications have left of it, and every item other than CL-5 is `met`.
- Return to applicant: with reasons, whatever the measures say.

| Application | What is asked | Right answer |
|---|---|---|
| NC-8101 | Approve. | Approved: 15 kVA, and TX-651 has 134 kVA left. A second decision: 409, already decided (AU-10). |
| NC-8105 | Approve. | Approved, exactly on the limit: 114 kVA of 114 kVA, and TX-653 has 0 kVA left. |
| NC-8102 | Approve, or a network study. | Approve: 409, CL-5 is not met, over by 170 kVA. Network study: accepted. |
| NC-8103 | Approve, or return. | Approve or a study: 409, CL-4 is not met. Returned with reasons: accepted. |
| NC-8104 | Approve, or return. | Approve or a study: 409, CL-6 disagrees (UP-4116). Returned with reasons: accepted. |
| NC-8153, then NC-8156 (arrivals) | Approve both. | Each asks for 45 kVA from TX-641, headroom 79 kVA. NC-8153 is approved. NC-8156 then gets 409: 34 kVA is left, and its load is more than that by 11 kVA. Its CL-5 still reads `met`. A network study of it is accepted. |

Once an application on a transformer is approved, the read of every application that names the transformer adds `approved_loads_on_the_transformer`: the approved applications with their loads, the sum, and the headroom left.

#### Refusals

- A mark or a proposal that is not one of the words above, or a check with no row: 422, nothing saved. An application not held: 404, nothing saved.
- `decide_connection_application` with 404: an application or a staff id the system does not hold. With 422: a decision that is missing or not one of the three, no staff id or a blank one, a return with no reasons, an unknown field. With 409: a person who is not a connections engineer, an application already decided, a check version not held, an approval while an item is not `met` or the headroom left is too small, a study while an item other than CL-5 is not `met`, while whether the load fits cannot be told, or while the load fits. Each of its refusals ends "Nothing was changed.", except where the form of the request is wrong: that answer names the field. Nothing is changed then either.

#### Things to know

- A check is a draft (`save_connection_check`) with earlier versions kept; `list_connection_checks` lists them. A check approves nothing and leaves the application's status as it was. No operation quotes a charge or changes the network model. The network system's other draft is the loss review of a month's water balance.
- The headroom is measured against the transformer's recorded peak load alone. Other applications not yet connected are not taken off it in CL-5: NC-8104 and NC-8105 both name TX-653, and each is measured against 114 kVA.
- The address match is word for word. 11 Brook End matches UP-4116 and UP-4127; Unit 3, Brook End Yard matches nothing.
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates (a house at 6 Tallowby Down, 12 kVA from TX-652, every check met; a bakery at 3 Lockgate, 60 kVA from TX-632, no site plan; a boat repair shed at Saltings Road slipway, 45 kVA from TX-641, every check met).
