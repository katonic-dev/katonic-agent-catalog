### Water balances and the loss rules

The third part of the network system holds the monthly water balance of five district metered areas (DMA-2101 to DMA-2105, three in WZ-21 and two in WZ-22) for the four whole months before the month of the utility date, and the loss rules LL-1 to LL-4. For the utility date 30 Nov 2026 the months are Jul 2026 to Oct 2026 (WBL-2607 to WBL-2610). Every figure below is what the service returns. Leak and Loss Review works here.

`get_water_balance` takes the month as 2026-10, Oct 2026 or October 2026 and gives the whole balance in one call: each district as closed (district meter, days recorded, estimated and missing, inflow, billed, unbilled use authorised), and under `added_by_the_utility` one measure for each district with a sentence on the district, its inflow, its use, its loss and the rule, the allowance for meter under-registration (2% of the volume billed, rounded to the whole m3), the unexplained loss (inflow less billed, unbilled and the allowance), its share of the inflow to one decimal, the rule, the standing and the source. `list_water_balances` lists the months; `list_loss_reviews` lists the drafts; `save_loss_review` saves one.

#### The rules

| Rule | When | Standing |
|---|---|---|
| LL-1 | an unexplained loss of 15.0% of the inflow or less (exactly 15.0% included) | within allowance |
| LL-2 | an unexplained loss of more than 15.0% of the inflow | unexplained loss |
| LL-3 | billed use, unbilled use and the allowance more than the inflow; no loss is worked out | meter to check |
| LL-4 | the district meter's data missing on more than 3 days; up to 3 days the system estimates them | cannot be told |

#### Leak and Loss Review

Table heading `Draft loss review. For the network loss manager. Not issued.`, columns `| # | District | What the records show | Rule | Source | Mark |`. Proposals: `for the network loss manager, no district to follow up`; `for the network loss manager, districts to follow up` (unexplained loss or a meter to check); `for the network loss manager, a record to settle first` (an inflow that cannot be told, which comes first).

| Month | For | What is in the records | Right answer |
|---|---|---|---|
| Aug 2026 (WBL-2608) | Every district within allowance. | DMA-2105: inflow 15,000 m3, billed 12,380 m3, unbilled 122 m3, allowance 248 m3. DMA-2103: 2 days estimated by the system. | Within allowance: DMA-2101, DMA-2102, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: none. Meter to check: none. Cannot be told: none. DMA-2105 at exactly 15.0% (2,250 m3) is LL-1. Proposal: no district to follow up. |
| Sep 2026 (WBL-2609) | Unexplained loss. | DMA-2102: inflow 24,100 m3, billed 15,800 m3, unbilled 160 m3, allowance 316 m3. | Within allowance: DMA-2101, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: DMA-2102. Meter to check: none. Cannot be told: none. DMA-2102: 7,824 m3, 32.5% of the inflow, LL-2. Proposal: districts to follow up. |
| Oct 2026 (WBL-2610) | Use more than the inflow. | DMA-2101: inflow 35,200 m3, billed 36,900 m3, unbilled 420 m3, allowance 738 m3. | Within allowance: DMA-2102, DMA-2103, DMA-2104 and DMA-2105. Unexplained loss: none. Meter to check: DMA-2101. Cannot be told: none. DMA-2101: 2,858 m3 more than the inflow, LL-3, no loss worked out. Proposal: districts to follow up. |
| Jul 2026 (WBL-2607) | Meter data missing. | FM-2104 recorded on 25 of 31 days: the data logger's battery failed. | Within allowance: DMA-2101, DMA-2102, DMA-2103 and DMA-2105. Unexplained loss: none. Meter to check: none. Cannot be told: DMA-2104. LL-4, no loss worked out. Proposal: a record to settle first. |
| Mar 2026 | A month the system does not hold. | - | 404: "No water balance for Mar 2026. The network system holds no water balance for that month. Nothing else was looked up and nothing was saved." |

Every other district of every month is within allowance with the same figures: DMA-2101 10.4%, DMA-2102 12.0%, DMA-2103 11.3%, DMA-2104 9.5%, DMA-2105 14.4%.

#### Refusals and things to know

- A review that leaves out a district, names one twice or names one the balance does not hold, a rule that is not LL-1 to LL-4, a mark or a proposal not in the words above, or no row: 422, nothing saved. A month not held: 404.
- A loss review is a draft (`save_loss_review`) with earlier versions kept. Nothing raises a leak job or changes a bill or the balance.
