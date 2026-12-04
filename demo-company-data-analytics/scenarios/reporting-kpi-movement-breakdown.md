### Movement requests

The semantic model keeps a monthly series of net revenue and of orders by region and channel for the three months before the company date's month. A movement request names a metric and two months. The cases are DTKM-201 to DTKM-204. KPI Movement Breakdown works here.

`get_movement_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_movement_rules` gives the rules.

#### The rules of a KPI movement breakdown

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-KM-1 | Change: The total change of the metric from the first month to the second, as a figure and a percentage. A change of less than 0.5% either way is flat, and a change of exactly 0.5% is a movement. | A change of exactly 0.5% is a movement, not flat. |
| DT-KM-2 | By region: The change of each region and its share of the total change, largest share first. A region with half of the total change or more makes it concentrated; otherwise it is spread. | A member with exactly half of the change makes it concentrated. |
| DT-KM-3 | By channel: The change of each channel and its share of the total change, largest share first, concentrated or spread as for the regions. | None. |
| DT-KM-4 | Offsets: The regions and channels that moved against the total change. | None. |

#### KPI Movement Breakdown

Table heading `Draft KPI movement breakdown. For the analyst. Not sent.`, columns `| # | Rule | What the series shows | Source | Mark |`, one row for each rule. Marks: `rose`, `fell`, `flat`, `concentrated`, `spread`, `offsets`, `no offsets`, `not worked out`. Proposals, the first that applies: `for the analyst, the change is flat: say so, and break down no share of it`; `for the analyst, write the explanation, naming the members that moved against the total`; `for the analyst, write the explanation, starting from the member that carries most of the change`; otherwise `for the analyst, write the explanation from the contributions set out`. Saved with `save_movement_breakdown` (draft); `list_movement_breakdowns` lists the drafts. The agent's folder is [data-analytics/agents/kpi-movement-breakdown](../data-analytics/agents/kpi-movement-breakdown/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTKM-201 | A rise carried by one region. | DTKM-201: net revenue of the two months before the company date's month; North's online and trade sales rose. | DT-KM-2 concentrated: "By region, largest share first: North +USD 117,374.40, 83.7% of the change; West +USD 19,098.75, 13.6% of the change; East +USD 9,702.00, 6.9% of the change; South -USD 5,872.50, -4.2% of the change. North carries half of the change or more." DT-KM-3 spread: "By channel, largest share first: trade +USD 56,430.00, 40.2% of the change; online +USD 55,071.90, 39.3% of the change; key account +USD 28,800.75, 20.5% of the change. No channel carries half of the change." DT-KM-4 offsets: "South (-USD 5,872.50) moved against the total change." Proposal: `for the analyst, write the explanation, naming the members that moved against the total`. |
| DTKM-202 | A fall with members against it. | DTKM-202: orders of the same two months; online orders fell in every region and trade orders rose in the West. | DT-KM-2 concentrated: "By region, largest share first: North -240 orders, 51.1% of the change; South -180 orders, 38.3% of the change; East -120 orders, 25.5% of the change; West +70 orders, -14.9% of the change. North carries half of the change or more." DT-KM-3 concentrated: "By channel, largest share first: online -580 orders, 123.4% of the change; key account no change; trade +110 orders, -23.4% of the change. Online carries half of the change or more." DT-KM-4 offsets: "West (+70 orders) and trade (+110 orders) moved against the total change." Proposal: `for the analyst, write the explanation, naming the members that moved against the total`. |
| DTKM-203 | A flat change. | DTKM-203: net revenue of the third and second months back; North up and South down by about the same. | DT-KM-1 flat: "DTL-1 Net revenue went from USD 3,918,000.00 in August 2026 to USD 3,918,915.75 in September 2026: +USD 915.75, +0.02%, less than 0.5% either way, so flat." DT-KM-2 not worked out: "The total change is flat, so no share of it by region is worked out." Proposal: `for the analyst, the change is flat: say so, and break down no share of it`. |
| DTKM-204 | The flat line at its edge. | DTKM-204: orders of the third and second months back; 20,000 then 20,100. | DT-KM-1 rose: "DTL-2 Orders went from 20,000 orders in August 2026 to 20,100 orders in September 2026: +100 orders, +0.50%, exactly 0.5%, which is a movement." DT-KM-3 concentrated: "By channel, largest share first: online +60 orders, 60.0% of the change; trade +40 orders, 40.0% of the change; key account no change. Online carries half of the change or more." Proposal: `for the analyst, write the explanation, starting from the member that carries most of the change`. |

- `get_movement_review` with `DTKM-499` answers 404: "No movement request with id DTKM-499. The reporting and metrics system holds no movement request with that id. Nothing else was looked up and nothing was saved."
