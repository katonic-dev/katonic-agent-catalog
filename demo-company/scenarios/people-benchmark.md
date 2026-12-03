### People records: salary proposals

Operations of this part: `get_salary_benchmark` (parameter `proposal_id`), `list_salary_benchmarks`, `save_salary_benchmark`.

The read gives the salary proposal (its kind: new hire, pay review or promotion; the employee where there is one; the position, the grade proposed, the location, the yearly salary proposed, the contract's share of full time, who proposed it and when), the grade table's row for the grade and the location's pay zone. The pay zones: Northgate 1.00, Ferry Row 0.95, Port Ilvane 1.05. Under `added_by_the_company` the case sentence and one row per check SB-1 to SB-4, and the proposal. The band is the grade table's band times the pay factor, each end rounded to the nearest 100; a part-time salary is compared as its full-time equivalent; exactly on an end of the band is inside. The rules SB-1 to SB-5 are served in the read and restated by HB-16.

#### Salary Benchmark Check

Table heading: `Draft salary benchmark check. For the reward manager. Not issued.` Marks: met, out of band, does not apply, disagree, cannot tell.

| Case | What it is for | Right answer as the service gives it |
|---|---|---|
| SBP-5501 | Exactly at the top of the band (must not fire) | A new hire, installation engineer, G3, Port Ilvane, USD 52,500.00. SB-1: USD 37,800.00 to USD 52,500.00. SB-3 met: exactly at the top, inside, at 100.0% of the band. SB-2 and SB-4 do not apply. Proposal: `for the reward manager, inside the band` |
| SBP-5502 | Over the top of the band | A new hire, account manager, G4, Ferry Row, USD 61,000.00. SB-1: USD 43,700.00 to USD 58,900.00. SB-3 out of band: USD 2,100.00 over the top of the band. Proposal: `for the reward manager, an out-of-band salary to decide` |
| SBP-5503 | Part time: under the band as paid, inside it as a full-time equivalent (must not fire) | A pay review for EMP-3207, G1, Ferry Row, USD 13,200.00 for 0.60 of full time. SB-2: a full-time equivalent of USD 22,000.00. SB-3 met: against USD 20,900.00 to USD 28,500.00, inside, at 14.5% of the band. SB-4 met: G1 on the register. Proposal: `for the reward manager, inside the band` |
| SBP-5504 | A location with no pay zone | A pay review for EMP-3040, G4, Riverside office, USD 55,000.00. SB-1 and SB-3 cannot tell: no pay factor for Riverside office. Proposal: `for the reward manager, the band cannot be told` |
| SBP-5505 | The grade proposed disagrees with the register | A promotion for EMP-3010, G6, Northgate, USD 76,000.00. SB-4 disagree: by the register G4, so the grade for a promotion is G5; by the proposal G6. Neither is chosen. SB-3 met: inside USD 75,000.00 to USD 105,000.00. Proposal: `for the reward manager, the records disagree` |
| SBP-5599 | Not held | 404: `No salary proposal with id SBP-5599. The people system holds no salary proposal with that id. Nothing else was looked up and nothing was saved.` |

A save keeps a draft on the proposal with its version; `list_salary_benchmarks` reads them, oldest first.
