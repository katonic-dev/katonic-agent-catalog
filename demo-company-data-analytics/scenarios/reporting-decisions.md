### Who decides in the reporting and metrics system

A change is made in the name of a member of staff, by an operation marked (change), and is refused when a rule or a record forbids it. No agent makes one. `get_reporting_authority_rules` gives the rules of who decides, each with the person who holds it. DT-AU-1, nobody decides on their own request, stands for every change and is in the section of the data warehouse.

| Rule | What it says | Who holds it |
|---|---|---|
| DT-AU-31 | Retiring a dashboard: The BI lead decides whether a dashboard is retired, and then the dashboard's owner confirms. Where no owner is on file the BI lead decides alone and gives a reason. (DT-DR-2) | BI lead: Avery Nancarrow (EMP-3728); dashboard owner: as the record names, when the BI lead has decided to retire the dashboard |

#### Retiring or keeping a dashboard

`decide_dashboard_retirement` is a change and is given to no agent. The BI lead decides first, resting on a saved dashboard retirement list. To retire a dashboard with an owner other than the BI lead is an approval, in `approvals` of the review, and the owner then confirms it, or keeps the dashboard, on the same version of the list. The last decision is in `dashboard_decisions`. A dashboard that is retired carries `retired_on` and stays in the inventory; nothing is deleted.

Each case below needs a saved draft first: the version the answer names is version 1, with the marks the read gives. Every change also answers 404 for a record or a person that is not held, and 409 for a second decision, for a draft version that is not saved and for a draft whose mark does not agree with the records. A refusal changes nothing. The cases stand on any company date; the days are written for the date of this page.

DTRV-305 is a review of the sales and people workspaces that no agent's case reads, over DTB-1, DTB-8, DTB-9, DTB-10 and DTB-11.

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTB-9 of DTRV-305 | Two decisions, in their order. | Unused, last viewed 141 days back, owned by EMP-3350. | EMP-3350 first: refused, "confirms its retirement once the BI lead, Avery Nancarrow (EMP-3728), has decided on it (DT-AU-31)." EMP-3728 retires it: "DTB-9 is not retired yet". EMP-3350 then retires it, and `get_dashboard` shows `retired_on`. |
| DTB-8 of DTRV-305 | The last day of the window. | Last viewed exactly 90 days back, so in use. | EMP-3728 retires it: refused, "It is in use, and a dashboard in use is not retired (DT-DR-1)." |
| DTB-10 of DTRV-305 | No owner on file. | Owner missing, last viewed 233 days back. | EMP-3728 retires it and gives no reason: refused, "the BI lead gives a reason (DT-DR-2, DT-AU-31)." With a reason it is retired by the BI lead alone. |
| DTB-11 of DTRV-305 | The owner does not confirm. | Published 160 days back and never viewed, owned by EMP-3730. | EMP-3728 retires it, and EMP-3730 then keeps it: "DTB-11 is kept, and the dashboard is unchanged." |

- DTB-1 is in use. It and DTB-8 need no decision, so the review's status is decided once DTB-9, DTB-10 and DTB-11 have their last decision.
- A dashboard retired on one review is closed on another. With DTB-9 retired on DTRV-305, a decision on it in DTRV-301 is refused: "DTB-9 Legacy customer segment report was retired on 30 Nov 2026". A review whose last open dashboard is retired on another is decided.
