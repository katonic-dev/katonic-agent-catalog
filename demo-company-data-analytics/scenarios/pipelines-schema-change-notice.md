### Schema change notices

When a schema change is approved (DTS-605 to DTS-607), a notice is drafted for the owners of the tables, dashboards and model features it breaks, with the day it takes effect and how a consumer migrates, as the change owner wrote it at approval. The cases are DTCN-701 to DTCN-703. Schema Change Notice works here.

`get_change_notice_review` gives the whole case in one call, with one measure for each part of the notice under `added_by_the_company`. `get_notice_rules` gives the rules; `list_schema_changes` gives the schema changes.

#### Schema Change Notice

Table heading `Draft schema change notice. For the change owner. Not sent.`, columns `| # | Part of the notice | What it says | Source | Mark |`, one row for each part of the notice. Marks: `change`, `must migrate`, `owner missing`, `migration on file`, `no migration`. Proposals, the first that applies: `for the change owner, write how a consumer migrates before the notice is sent`; `for the change owner, name an owner for each consumer with none before the notice is sent`; otherwise `for the change owner, edit and send the notice to the owners listed`. Saved with `save_change_notice` (draft); `list_change_notices` lists the drafts. The agent's folder is [data-analytics/agents/schema-change-notice](../data-analytics/agents/schema-change-notice/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTCN-701 | Ready to send. | DTCN-701 for DTS-605, DTT-14 sales.DailyRevenue. | Every consumer that breaks has an owner to tell, and the way to migrate is on file. DTS-605 change: "DTT-14 sales.DailyRevenue: rename the column Orders to OrderCount, approved by Sidony Polwhele (EMP-3723) on 27 Nov 2026 at 16:00; it takes effect on 14 Dec 2026." DTB-1 must migrate: "DTB-1 Daily orders, a dashboard owned by Wilhelmina Corrow (EMP-3350), reads Orders of DTT-14 sales.DailyRevenue, so it breaks: its owner is told. It had 1,850 views over the last 30 days." Migration migration on file: "As written when the change was approved: Read OrderCount in place of Orders; the values are the same." Proposal: `for the change owner, edit and send the notice to the owners listed`. |
| DTCN-702 | No migration. | DTCN-702 for DTS-606, DTT-13 sales.Customers. | Migration no migration: "No way to migrate was written when the change was approved, so the notice cannot say how a consumer migrates." Proposal: `for the change owner, write how a consumer migrates before the notice is sent`. |
| DTCN-703 | A consumer with no owner. | DTCN-703 for DTS-607, DTT-20 service.VisitPerformance. | DTB-6 owner missing: "DTB-6 Technician league table, a dashboard with no owner on file, reads Week of DTT-20 service.VisitPerformance, so it breaks: no one is on file to tell. It had 6 views over the last 30 days." Proposal: `for the change owner, name an owner for each consumer with none before the notice is sent`. |

- `get_change_notice_review` with `DTCN-499` answers 404: "No change notice with id DTCN-499. The pipelines and data quality system holds no change notice with that id. Nothing else was looked up and nothing was saved."
