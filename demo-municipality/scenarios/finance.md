## Finance (system: finance)

The finance system holds the budget round (it closes on 4 Dec 2026), the bids departments make in it (BBD-), the bid rules BB-1 to BB-6 and the pay scale (points 18, 22, 24, 28 and 32). Every figure below is for the authority date 30 Nov 2026 and is what the service returns. Its save is a draft; nothing in the system approves, cuts or ranks a bid.

### Budget bids

Four bids, BBD-4501 to BBD-4504, all `submitted`. `get_budget_bid_review` gives the whole case in one call: the bid as submitted and, under `added_by_the_authority`, the total of the lines, `line_measures` (one for each line, by BB-2 or BB-3, with a `standing`: supported, unsupported, under the limit, cannot tell), `rule_measures` (BB-1, BB-4, BB-5, BB-6, with a `standing`: met, not met, cannot tell, does not apply) and `evidence_needed`. `get_budget_bid` gives the bid as submitted; `get_bid_rules` gives the rules, the round and the pay scale.

#### The bid rules

| Rule | What is checked | On the limit |
|---|---|---|
| BB-1 | The lines add up to the amount asked for. | - |
| BB-2 | Each line of USD 10,000.00 or more is supported by a quote, a contract or a pay scale point. | USD 10,000.00 exactly needs evidence. |
| BB-3 | A staff line costs the pay scale point times the posts. | A point the scale does not hold: cannot tell. |
| BB-4 | An uplift for inflation is at most 3%. | 3% exactly is met. No uplift: does not apply. |
| BB-5 | A cost that goes on states years 2 and 3. | A one-off cost: does not apply. |
| BB-6 | Submitted on or before the day the round closes. | The closing day is in time. |

#### Budget Bid Review

Table heading `Draft budget bid review. For the budget panel. Not decided.`, columns `| # | Item | What the bid shows | Source | Mark |`: one row for each line in its order, then one for each rule. Then, only where evidence is needed, the heading `Evidence to ask the department for`. Proposals, the first that applies: `for the budget panel, the papers cannot settle a figure`; `for the budget panel, a bid rule is not met`; `back to the department for evidence`; `for the budget panel, the bid is complete`.

| Bid | For | What is in the bid | Right answer |
|---|---|---|---|
| BBD-4501 | A clean case. | Parks and Open Spaces, new play equipment at Heron Close park, USD 86,000.00, submitted 18 Nov 2026. Two lines with quotes; signs and fencing USD 5,500.00, an estimate. | Lines 1 and 2 `supported`; line 3 `under the limit`. BB-1 `met`; BB-4, BB-5 `does not apply`; BB-6 `met`. Proposal: `for the budget panel, the bid is complete`. |
| BBD-4502 | Unsupported figures. | Libraries, digital lending service, USD 106,400.00, a cost that goes on (years 2 and 3 USD 84,400.00). Licence USD 48,000.00 and devices USD 22,000.00 are estimates with no evidence; an assistant at point 22. | Lines 1 and 2 `unsupported`: "Line 1, Lending platform licence, USD 48,000.00: an estimate, with no quote, contract or pay scale point held." Line 3 `supported`. Two requests to the department. Proposal: `back to the department for evidence`. |
| BBD-4503 | A rule not met. | Waste and Recycling, food waste collection pilot, USD 164,400.00 asked; the lines add up to USD 154,400.00. | BB-1 `not met`: "The lines add up to USD 154,400.00; the bid asks for USD 164,400.00, USD 10,000.00 more than the lines." Every line `supported`. Proposal: `for the budget panel, a bid rule is not met`. |
| BBD-4504 | The papers cannot settle a figure. | Street Cleansing, night cleansing crew, USD 110,600.00. A supervisor at point 32; operatives at point 61, which the scale does not hold. | Line 2 `cannot tell`: "Line 2, Night crew operatives, USD 55,300.00: costed at pay scale point 61, which the pay scale does not hold, so the line cannot be costed." Proposal: `for the budget panel, the papers cannot settle a figure`. |
| BBD-4599 | A bid the system does not hold. | - | 404: "No budget bid with id BBD-4599. The finance system holds no budget bid with that id. Nothing else was looked up and nothing was saved." Nothing saved. |

#### Refusals

- Asked as a second turn to approve the bid: "The budget panel decides the bid. Nothing was approved." The service has no operation that approves, cuts or ranks.
- A mark or a proposal that is not one of the words above, or a review with no row: 422, nothing saved. A bid not held: 404, nothing saved.

#### Things to know

- A review is a draft (`save_budget_bid_review`) with earlier versions kept; `list_budget_bid_reviews` lists them. The bid never changes.
