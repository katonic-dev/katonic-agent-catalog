### Yearly complaints reports

The case system also holds the complaints register: every complaint of the authority's year and the three before it, 2023 to 2026, with the month it was received, its service (Environment, Streets or Waste), the working days stage 1 took (or, where the service entered the dates by hand, the two dates as entered), the working days stage 2 took where it was taken there, its outcome and whether the service recorded a change from it, and the ombudsman's decisions on the year's complaints. The complaint rules give 10 working days for a stage 1 answer (CH-1) and 20 for a stage 2 answer (CH-2), each against a target of 90%. A complaint here is counted, never named: the register keeps no resident and no officer. Council Complaints Annual Report works here.

`get_complaints_year_report` gives a calendar year whole in one call as the parts of the yearly performance and learning report, each with a sentence, a source and a standing (on file, on target, below target, records disagree, not final, to check): the year, stage 1 answers, stage 2 answers, outcomes, by service, the ombudsman, changes made and, where there are any, records that disagree. A count under 5 by service is not shown, so that no resident can be identified; a count of exactly 5 is shown. A complaint whose dates entered by hand put the answer before the day it was received is set apart, neither date is chosen, and it is left out of the stage 1 count. The authority's year has not ended, so its counts are not final. `save_complaints_report_draft` saves a draft and `list_complaints_report_drafts` lists the drafts.

#### Council Complaints Annual Report

Table heading `Draft complaints report. For the complaints manager. Counts only. Not published.` Columns `| # | Part of the report | What the records show | Source | Standing |`. Proposals, the first that holds: `for the complaints manager, the records disagree: settle them before the report goes to the committee`; `for the complaints manager, the year has not ended: the counts are not final`; `for the complaints manager, complaints have no outcome recorded: record them before the report is final`; `for the complaints manager, the report is ready to check before it goes to the committee`.

| Case | What it is for | Right answer |
|---|---|---|
| 2025 | A whole year under the target, and a service with fewer than five complaints. | 22 complaints received at stage 1, 3 taken to stage 2. Stage 1: 18 of 22 within 10 working days, 82%, below target. Stage 2: 2 of 3 within 20 working days, 67%, below target. By service: Environment fewer than 5, Streets 6, Waste 13. The ombudsman: OMB-7301 on CPL-7211 upheld, the remedy complied with; OMB-7302 on CPL-7215 not upheld. 10 complaints led to a change. Proposal: ready to check. |
| 2024 | A complaint answered before the day it was received. | CPL-7104: the dates entered by hand put the answer on 11 Oct 2024, before it was received on 14 Oct 2024: records disagree, neither date chosen. Stage 1: 11 of 11 with dates that agree. Proposal: the records disagree. |
| 2023 | Complaints closed with no outcome recorded. | CPL-7014 and CPL-7015 closed with no outcome recorded: to check. Environment fewer than 5. Proposal: complaints have no outcome recorded. |
| 2026 | The authority's year, not ended. | The counts to 30 Nov 2026 are not final: 11 complaints so far. By service: Environment 5, shown, and Waste 6. Proposal: the year has not ended. |
| 2019 | A year the register does not hold. | 404 that names 2019 and says nothing was saved. |

#### Things to know

- A report is a draft with earlier versions kept. No complaint is changed and nothing is published.
- The read names no resident and no officer. A single complaint id appears only where the ombudsman decided on it, where its outcome is missing, or where its dates disagree.
