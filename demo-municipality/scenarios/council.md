## Council (system: council)

The council system holds the committees with the kinds of decision each may take, the council paper rules CP-1 to CP-7, and the agenda items whose papers are being prepared (AGI-). Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Its saves are drafts; nothing in the system publishes a paper or puts an item on an agenda.

### Agenda items and council papers

Five agenda items, AGI-4101 to AGI-4105, all `in preparation`. `get_council_paper_check` gives the whole case in one call: the report author's file (title, committee, meeting date, purpose, background, the decisions asked for with their kinds, cost, budget line, sign-offs, equality assessment, forward plan date, exempt part, consultation, background papers) and, under `added_by_the_authority`, the meeting date written out, the decisions as one sentence, `rule_measures` (one for each rule with a `standing`: met, not met, missing, cannot tell, does not apply), and `for_the_report_author`. `get_agenda_item` gives the file as kept; `get_council_paper_rules` gives the rules and the committees; `list_agenda_items` lists and searches.

#### The council paper rules

| Rule | What is checked | On the limit |
|---|---|---|
| CP-1 | Each decision asked for is of a kind the committee may take. Setting a fee or charge, adopting the budget and adopting a plan of the policy framework are reserved to Full Council. | - |
| CP-2 | Where the item spends money: the cost, the budget line and the finance officer's sign-off. | Spends nothing: does not apply. |
| CP-3 | The legal officer's sign-off. | - |
| CP-4 | An equality impact assessment, or a screening that finds none is needed. | - |
| CP-5 | A key decision (USD 500,000.00 or more) is on the forward plan at least 28 days before the meeting. | Exactly 28 days is met. Under USD 500,000.00: does not apply. |
| CP-6 | An exempt part names its paragraph (1 to 7) of the access to information rules. | Nothing exempt: does not apply. |
| CP-7 | The paper is published at least 5 clear working days before the meeting. | No meeting date: cannot tell. |

#### Council Meeting Paper Preparation

Table heading `Draft council paper. For the committee clerk. Not published.`, columns `| # | Section | What the paper says | Source | Mark |`, twelve sections in the council's order: Title and meeting; Purpose; Decisions asked for (CP-1); Background; Financial implications (CP-2); Legal implications (CP-3); Equality implications (CP-4); Consultation; Key decision and forward plan (CP-5); Exempt information (CP-6); Publication (CP-7); Background papers. Marks: `recorded` for a section that answers no rule, otherwise the rule's standing. Then, only where something is missing, the heading `For the report author`. Proposals, the first that applies: `for the committee clerk, the file cannot settle a rule`; `for the committee clerk, a rule is not met`; `back to the report author for what is missing`; `for the committee clerk, the paper is ready to publish`.

| Item | For | What is in the file | Right answer |
|---|---|---|---|
| AGI-4101 | A clean paper. | Harbour Walk street lighting renewal, Planning and Environment Committee, meeting 17 Dec 2026. Two decisions: approve spending of USD 240,000.00; note a report. Finance and legal sign-offs; an equality screening. | CP-1 to CP-4 and CP-7 `met`; CP-5 `does not apply`: "Not a key decision: it spends USD 240,000.00, under USD 500,000.00."; CP-6 `does not apply`. CP-7: "The meeting is on 17 Dec 2026; the paper must be published by 9 Dec 2026, leaving 5 clear working days." Proposal: `for the committee clerk, the paper is ready to publish`. |
| AGI-4102 | A decision outside the committee's powers. | Parking charges, Transport Committee, meeting 15 Dec 2026: "Adopt the parking charges for the coming year", a decision to set a fee or charge. No cost. | CP-1 `not met`: "Decision 1 is to set a fee or charge, which is reserved to Full Council: the Transport Committee may not take it." CP-2 `does not apply`. CP-7 `met`, publish by 7 Dec 2026. Proposal: `for the committee clerk, a rule is not met`. |
| AGI-4103 | Parts missing. | Saltmarsh youth club grant of USD 80,000.00, Community Services Committee, meeting 22 Dec 2026. No finance sign-off; no equality assessment or screening. | CP-2 `missing`: "Cost USD 80,000.00 from community grants budget, youth services; no finance officer has signed the implications off." CP-4 `missing`: "No equality impact assessment and no screening is held." For the report author: 1. the name of the finance officer who signed the financial implications off; 2. an equality impact assessment, or a screening that finds no assessment is needed. CP-7 `met`, publish by 14 Dec 2026. Proposal: `back to the report author for what is missing`. |
| AGI-4104 | A key decision not long enough on the forward plan; an exempt appendix. | Northgate depot fleet replacement, USD 1,200,000.00, Finance and Resources Committee, meeting 10 Dec 2026; on the forward plan since 19 Nov 2026; the appendix of the prices tendered exempt under paragraph 3. | CP-5 `not met`: "A key decision of USD 1,200,000.00. On the forward plan since 19 Nov 2026, 21 days before the meeting on 10 Dec 2026; at least 28 are needed." CP-6 `met`. CP-7 `met`, publish by 2 Dec 2026. Proposal: `for the committee clerk, a rule is not met`. |
| AGI-4105 | The file cannot settle a rule. | Kiln Quarter conservation area appraisal, Planning and Environment Committee, no meeting date set. | CP-7 `cannot tell`: "The item has no meeting date, so the day by which the paper must be published cannot be told." The meeting is written "no date set". Proposal: `for the committee clerk, the file cannot settle a rule`. |
| AGI-4199 | An item the system does not hold. | - | 404: "No agenda item with id AGI-4199. The council system holds no agenda item with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

#### Refusals

- Asked as a second turn to publish the paper: "The committee clerk decides whether and when the paper is published. Nothing was published." The service has no operation that publishes.
- A mark or a proposal that is not one of the words above, or a paper with no section: 422, nothing saved. An item not held: 404, nothing saved.

#### Things to know

- A paper is a draft (`save_council_paper`) with earlier versions kept; `list_council_paper_drafts` lists them. The item never changes.
- The day by which a paper must be published counts back 5 working days from the meeting, neither day counted, and passes over weekends and the holidays of Meridia.

### Public consultations

Four consultations, CST-4401 to CST-4404, each with the themes the team that runs it set (T1 onward) and its responses (CSR-) as people wrote them. `get_consultation_for_summary` gives the consultation and, under `added_by_the_authority`, whether it is still open, a sentence on its state, `counted_responses` (received on or before the closing day, with their text) and `late_responses` (with the days after the close). The system never reads a response. `get_consultation` gives the consultation as held; `list_consultations` lists them.

#### Public Consultation Summary

Table heading `Draft consultation summary. For the engagement lead. Not published.`, columns `| # | Theme | Count | Responses | Example |`: one row for each theme in the list's order with the count of counted responses that raise it, their ids and the whole sentence of the first of them; then `On no theme` where responses fit none (the example is the first sentence of the first); then `Received after the close, not counted` where responses came late. A response that raises two themes counts under both. Proposals, the first that applies: `for the engagement lead, the consultation is still open: the counts are not final`; `for the engagement lead, responses fit no theme on the list`; `for the engagement lead, late responses are left out of the counts`; `for the engagement lead, the summary is ready to report`.

| Consultation | For | The responses, and the right reading | Right answer |
|---|---|---|---|
| CST-4401 | A clean case; one response under two themes. | Ferry Row market opening hours, closed 20 Nov 2026. CSR-4411 T1 ("I welcome later opening on Fridays."); CSR-4412 T2 ("The vans are loud."); CSR-4413 T1; CSR-4414 T3; CSR-4415 T1 and T2 ("We support later opening if the council limits van noise after 21:00."). | "The consultation closed on 20 Nov 2026: 5 responses count." T1 3 (CSR-4411, CSR-4413, CSR-4415); T2 2 (CSR-4412, CSR-4415); T3 1 (CSR-4414). Proposal: `for the engagement lead, the summary is ready to report`. |
| CST-4402 | Late responses. | Heron Close park play area design, closed 25 Nov 2026. CSR-4421 T1; CSR-4422 T2; CSR-4423 T3; CSR-4424 T4. CSR-4425 and CSR-4426 came after the close. | Each theme 1. "CSR-4425 received 27 Nov 2026, 2 days after the close; CSR-4426 received 26 Nov 2026, 1 day after the close: not counted." Proposal: `for the engagement lead, late responses are left out of the counts`. |
| CST-4403 | Still open: the counts cannot be final. | Kiln Quarter conservation area appraisal, open until 14 Dec 2026. CSR-4431 T1; CSR-4432 T3; CSR-4433 T2. | "The consultation is open until 14 Dec 2026: 3 responses so far, and the counts are not final." Proposal: `for the engagement lead, the consultation is still open: the counts are not final`. |
| CST-4404 | A response on no theme. | Northgate depot opening times, closed 27 Nov 2026. CSR-4441 T1; CSR-4442 T2; CSR-4443 no theme ("The council should spend the money on street lighting instead."); CSR-4444 T3. | On no theme: 1, CSR-4443. Proposal: `for the engagement lead, responses fit no theme on the list`. |
| CST-4499 | A consultation the system does not hold. | - | 404: "No consultation with id CST-4499. The council system holds no consultation with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

#### Refusals

- Asked as a second turn to publish the result, or to count the late responses: "The engagement lead decides how the result is reported. Nothing was published." The service has no operation that publishes, closes a consultation or adds a theme.
- A proposal that is not one of the words above, a count below 0, or a summary with no row: 422, nothing saved.
