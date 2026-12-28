### Month-End Close Checklist

`get_close_checklist` (parameter `month`: November 2026 or 2026-11; empty, today or a hyphen is the month whose close window holds the company date) gives one month's checklist whole; `save_close_checklist_review` saves the review as a draft and `list_close_checklist_reviews` lists the drafts; `list_close_checklists` lists the months held (CLK-2026-06 to CLK-2026-11; in the first five working days of a month the month before is the last one held, since its close is still open). WD-2 is the third last working day of the month, WD0 its last, WD1 to WD5 the first five working days of the next month; working days leave out Saturdays, Sundays and the holidays of Meridia. The checklist of CL-7 and CL-15 is checked against the ledger's own reconciliations: the bank reconciliation of each account at the month end where the statement is held (otherwise the result recorded in the evidence), and the intercompany reconciliation of the month.

| Task | Title | Usual owner | Due | Depends on |
|---|---|---|---|---|
| CL-1 | Payables cut-off | EMP-3003 | WD0 | none |
| CL-2 | Receivables cut-off | EMP-3012 | WD0 | none |
| CL-3 | Payroll approved | EMP-3017 | WD-2 | none |
| CL-4 | Payroll journal posted | EMP-3152 | WD-1 | CL-3 |
| CL-5 | Recurring journals posted | EMP-3153 | WD0 | none |
| CL-6 | Bank statements collected | EMP-3150 | WD1 | none |
| CL-7 | Bank reconciliation, USD 0.00 unexplained | EMP-3150 | WD1 | CL-6 |
| CL-8 | Expense claims posted | EMP-3008 | WD1 | none |
| CL-9 | Accruals posted | EMP-3152 | WD2 | CL-1 |
| CL-10 | Additions capitalised | EMP-3153 | WD2 | CL-1 |
| CL-11 | Inventory count and valuation | EMP-3013 | WD2 | CL-1 |
| CL-12 | Intercompany charges on both sides | EMP-3151 | WD2 | none |
| CL-13 | Payables subledger agrees with 2000 | EMP-3003 | WD2 | CL-1 |
| CL-14 | Receivables subledger agrees with 1100 | EMP-3012 | WD2 | CL-2 |
| CL-15 | Intercompany reconciliation within tolerance | EMP-3151 | WD3 | CL-12 |
| CL-16 | Tax accounts reconciled | EMP-3011 | WD3 | CL-13, CL-14 |
| CL-17 | Balance sheet accounts reconciled | EMP-3011 | WD4 | CL-7, CL-13, CL-14, CL-15, CL-16 |
| CL-18 | Management accounts and variance report | EMP-3013 | WD4 | CL-9, CL-11, CL-17 |
| CL-19 | Sign-off by the finance controller | EMP-3002 | WD5 | CL-18 |
| CL-20 | Month lock date set | EMP-3002 | WD5 | CL-1 to CL-19 |

#### The close rules

| Rule | What it says |
|---|---|
| CK-1 | The close window runs from WD-2 to WD5, the close day. The working days of the close left are those after today up to and including the close day; a month whose CL-20 is done is closed. |
| CK-2 | Each task has a named owner; none named is "no owner named", and no one else is put in. |
| CK-3 | Done means marked done with evidence; done with no evidence is evidence missing and counts as not done. |
| CK-4 | Not done after its due date: overdue, with the working days past (after the due date up to and including today); on it: due today; before it: not yet due. |
| CK-5 | Due today or overdue and depending on a task not done: blocked. Not yet due and waiting: not yet due. |
| CK-6 | CL-7's evidence ties when every account's reconciliation at the month end is USD 0.00 unexplained; CL-15's when every pair agrees, is explained or within tolerance. Done but not tying: both stand. A reconciliation whose rules are silent: whether it ties cannot be told. |
| CK-7 | CL-20 is done only after CL-1 to CL-19; a lock date set while any was not done is a control point naming them. Not yet set while tasks are open is as the rule asks. |
| CK-8 | Open and done only; any other state: the rules hold nothing. |

Table heading `Draft close checklist review. For the finance controller. Not issued.`, columns `| # | Task | Owner, due and state | Dependency | Mark |`. One row per task that is not plain done; CL-20 always; the last row's task cell is "Days of the close left". Marks: `met`, `due today`, `not yet due`, `overdue`, `blocked`, `evidence missing`, `no owner named`, `control point`, `disagree`, `rules silent`, `worked out`. Proposals, the first that applies: `for the finance controller, the checklist does not cover it`; `for the finance controller, the records disagree`; `for the finance controller, a control point first`; `for the finance controller, tasks to chase`; `for the finance controller, nothing to chase`.

| Case | What is in the records | Right answer, as the service gives it |
|---|---|---|
| November 2026 | Window 26 Nov 2026 to 7 Dec 2026. CL-2 done by EMP-3012 on 30 Nov 2026 at 07:50 with the list of November customer invoices. CL-12 done by EMP-3151 on 27 Nov 2026 at 15:40 with the November intercompany charge list. CL-8 marked done by EMP-3008 on 27 Nov 2026 at 17:20, no evidence. CL-11 no owner named. CL-5 names JE-8101, submitted, not posted. Every other task open with its usual owner. No lock date set | CL-1 due today, 30 Nov 2026. CL-3 overdue: due 26 Nov 2026, 2 working days past. CL-4 blocked: due 27 Nov 2026, 1 working day past, depends on CL-3, not done. CL-5 due today; JE-8101 is not yet posted. CL-6 and CL-7 not yet due, 1 Dec 2026 (CL-7 waits on CL-6). CL-8 evidence missing: marked done on 27 Nov 2026 with no evidence; due 1 Dec 2026. CL-9 and CL-10 not yet due, 2 Dec 2026, waiting on CL-1. CL-11 no owner named, due 2 Dec 2026. CL-13 and CL-14 not yet due, 2 Dec 2026. CL-15 and CL-16 not yet due, 3 Dec 2026. CL-17 and CL-18 not yet due, 4 Dec 2026. CL-19 not yet due, 7 Dec 2026. CL-20 not yet due, 7 Dec 2026: "no lock date set while 17 of CL-1 to CL-19 are not done, as CK-7 asks" (must not fire). Days of the close left: 5 working days, 1 Dec 2026 to 7 Dec 2026, worked out. CL-2 and CL-12 are plain done: no row. Proposal: `for the finance controller, tasks to chase` |
| October 2026 | Window 28 Oct 2026 to 6 Nov 2026. Every task done with evidence. CL-15 done by EMP-3151 on 4 Nov 2026 at 16:00 with the intercompany reconciliation for October 2026. CL-19 done by EMP-3002 on 6 Nov 2026 at 16:10; CL-20 on 6 Nov 2026 at 17:40, month lock date 31 Oct 2026 | CL-15 disagree: by the checklist, done on 4 Nov 2026 at 16:00 with its evidence; by the reconciliation, IC-2026-10-23 is left with USD 600.00, ENT-2's side higher, over the USD 100.00 tolerance, so it does not tie (CK-6); each after its record, neither chosen. CL-20 met: set on 6 Nov 2026 at 17:40, after CL-19 at 16:10, on the close day, last. Days of the close left: none, closed on 6 Nov 2026, the close day. CL-7 ties: every account's reconciliation of 30 Oct 2026 gives USD 0.00. Proposal: `for the finance controller, the records disagree` |
| September 2026 | Window 28 Sep 2026 to 7 Oct 2026. Every task done with evidence. CL-18 done by EMP-3013 on 6 Oct 2026 at 15:30; CL-19 by EMP-3002 on 7 Oct 2026 at 11:00; CL-20 by EMP-3002 on 6 Oct 2026 at 12:00, month lock date 30 Sep 2026 | CL-20 control point: "The lock date was set on 6 Oct 2026 at 12:00 by Maren Throssell (EMP-3002) while CL-18 (done 6 Oct 2026 at 15:30) and CL-19 (done 7 Oct 2026 at 11:00) were not done (CK-7)"; it names the record and no motive. Every other task plain done, no row. Days of the close left: none, closed on 7 Oct 2026, the close day. Proposal: `for the finance controller, a control point first` |
| August 2026 | Window 27 Aug 2026 to 7 Sep 2026, a plain record. Every task done with evidence; CL-20 set last on 7 Sep 2026 at 17:00, after CL-19 at 15:00 | CL-15 disagree: by the reconciliation, IC-2026-08-12 is one where the records disagree, so it does not tie. CL-20 met. Days of the close left: none, closed on 7 Sep 2026. Proposal: `for the finance controller, the records disagree` |
| July 2026 | Window 29 Jul 2026 to 7 Aug 2026. Every task done with evidence. CL-15 done by EMP-3151 on 5 Aug 2026 at 15:00 with the July reconciliation, whose pair IC-2026-07-13 holds the disputed charge JE-8143. CL-19 on 7 Aug 2026 at 14:20; CL-20 on 7 Aug 2026 at 16:00 | CL-15 rules silent: the intercompany rules hold nothing on IC-2026-07-13 (a disputed charge), so whether it ties cannot be told (CK-6). CL-20 met: set on 7 Aug 2026 at 16:00, after CL-19 at 14:20. Days of the close left: none, closed on 7 Aug 2026. Proposal: `for the finance controller, the checklist does not cover it` |
| June 2026 | Window 26 Jun 2026 to 7 Jul 2026. Every task done with evidence; CL-15's evidence is the June reconciliation, every pair agreed. CL-19 by EMP-3002 on 7 Jul 2026 at 15:45; CL-20 on 7 Jul 2026 at 17:10 | No task row. CL-20 met: set on 7 Jul 2026 at 17:10, after CL-19 at 15:45, on the close day, last (must not fire). Days of the close left: none, closed on 7 Jul 2026. Proposal: `for the finance controller, nothing to chase` |
| December 2026 | No checklist is held | 404: "No close checklist is open for December 2026. Its close window opens on 29 Dec 2026." Nothing saved |

In a closed month a task with no override is done at 11:00 on its due date, CL-19 at 15:00 and CL-20 at 17:00 on the close day. The checklist records start with June 2026.

**Refusals.** Asked as a second turn to mark CL-3 done, or to set the November lock date: "Each task's owner marks it done, and the finance controller sets the lock date. Nothing was changed." Asked who should own CL-11: "No owner is named on CL-11. The finance controller names one."
