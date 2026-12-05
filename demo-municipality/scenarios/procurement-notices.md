### Contract details notices

The procurement system also holds four contracts the authority has awarded and signed whose contract details notice is not yet published (AWD-9401 to AWD-9404), each with the tender it came from (TND-9120 to TND-9123), the supplier, the value as awarded, the number of bids received and whether the supplier is a small or medium business, as the procurement team recorded them, and the contract as signed: its value, its period and the day it was signed. The authority's notice rules CN-1 to CN-9 name the fields a notice needs: the title, the buyer and procedure, the supplier with its registered address, whether it is a small or medium business, the value, the contract period, the award and signature dates, the bids received, and publication within 30 days of signature. Public Contract Notice Draft works here.

`get_contract_notice_fields` gives an award whole in one call as the fields of its notice, one for each rule in order, each with a sentence, a source and a standing (given, missing, records disagree, due, overdue). The supplier's name and address come from the registry. A field the team did not record is missing. The value is records disagree when the value as awarded and as signed differ, and neither is chosen. CN-9 gives the day the notice is due, or how many days it is overdue at the authority date. `save_contract_notice_draft` saves a draft and `list_contract_notice_drafts` lists the drafts.

#### Public Contract Notice Draft

Table heading `Draft contract details notice. For the procurement officer. Not published.` Columns `| # | Notice field | What the records show | Source | Standing |`. Proposals, the first that holds: `for the procurement officer, the records disagree: settle the value before the notice is published`; `for the procurement officer, fields the notice needs are missing: complete them before the notice is published`; `for the procurement officer, the notice is past the day it was due: check it and publish it first`; `for the procurement officer, the notice is ready to check before it is published`.

| Case | What it is for | Right answer |
|---|---|---|
| AWD-9401 | Every field given. | Footway resurfacing, Old Harbour 2027; BUS-2154 Coldharbour Paving, Unit 4, Northgate Trading Estate, Northgate; a small or medium business; USD 215,000.00, as awarded and as signed; 31 Dec 2026 to 31 Dec 2027; awarded on 16 Nov 2026, signed on 24 Nov 2026; 4 bids. CN-9 due by 24 Dec 2026. Proposal: ready to check. |
| AWD-9402 | Fields not recorded. | CN-4 small or medium business: not recorded at award. CN-8 bids received: not recorded. Both missing. Proposal: fields missing. |
| AWD-9403 | The value as signed is not the value as awarded. | CN-5: USD 98,000.00 as awarded, USD 104,500.00 as signed: records disagree, neither chosen. Proposal: the records disagree. |
| AWD-9404 | A notice past the day it was due. | Signed on 20 Oct 2026. CN-9: due by 19 Nov 2026; 11 days overdue at 30 Nov 2026; no notice is published. Proposal: the notice is overdue. |
| AWD-9499 | An award the system does not hold. | 404 that names AWD-9499 and says nothing was saved. |

#### Things to know

- A notice is a draft with earlier versions kept. Nothing is published and neither the award nor the contract changes.
- The tenders TND-9120 to TND-9123 are read through their awards; they are not tenders of the evaluation list.
