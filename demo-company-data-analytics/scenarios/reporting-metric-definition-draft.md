### Metric definition requests

A measure in use is put forward for a definition with the requester's words, the source SQL behind it and the BI calculations of the dashboards that show it. The business glossary holds the terms DTG-1 to DTG-8. The cases are the requests DTMQ-601 to DTMQ-603. Metric Definition Draft works here: a model picks the term and the formula, and the system measures the picks, checks the formula against the SQL and gives the rest.

`get_metric_definition_review` gives the whole case in one call, with one measure for each rule under `added_by_the_company`. `get_metric_definition_question` gives the words, the SQL, the calculations and the two closed lists, and names no person; `get_metric_definition_review` takes the model's answer as JSON text and measures it. `get_metric_definition_rules` gives the rules, the rule on the words a pick rests on and the glossary.

#### The metric definition rules

| Rule | What is checked | Exactly on the limit |
|---|---|---|
| DT-MD-1 | Business term: The term of the glossary the metric measures, picked with the words it rests on. | None. |
| DT-MD-2 | Formula: The expression the metric is worked out by, picked from the expressions of the source SQL and the BI calculations, with the words it rests on. | None. |
| DT-MD-3 | Source agreement: The formula matches where the source SQL holds it and every BI calculation uses it. It differs where the SQL holds it and a calculation uses another expression. It is not in the SQL where only a calculation holds it. Where no formula is proposed, it is not checked. | A formula matches only where the SQL holds it and every calculation uses it. |
| DT-MD-4 | Grain and filters: The grain is the source SQL's GROUP BY, and the filters its WHERE clause. | None. |
| DT-MD-5 | Owner: The owner named on the request, or blank. | None. |
| DT-MD-6 | Description: The glossary's words for the term proposed, or blank where no term is proposed. | The description is the glossary's, never the model's. |

#### Metric Definition Draft

Table heading `Draft metric definition. For the metric owner. Not published or certified.`, columns `| # | Rule | What the records show | Source | Mark |`, one row for each rule. Marks: `proposed`, `check the words`, `not a choice`, `none fits`, `matches`, `differs`, `not in the SQL`, `not checked`, `on file`, `blank`. Proposals, the first that applies: `for the metric owner, a pick is missing or not on its list: define the metric by hand`; `for the metric owner, no choice fits a part: define that part by hand`; `for the metric owner, the formula picked is not in the source SQL: settle the formula before anything is approved`; `for the metric owner, a BI calculation works the metric out differently: settle which is right before approving`; `for the metric owner, check the words a pick rests on, then approve or change the definition`; `for the metric owner, the owner field is blank: name an owner before the definition is approved`; otherwise `for the metric owner, approve or change the definition; it is not published or certified`. Saved with `save_metric_definition` (draft); `list_metric_definitions` lists the drafts. The agent's folder is [data-analytics/agents/metric-definition-draft](../data-analytics/agents/metric-definition-draft/).

| Case | For | What is in the records | Right answer |
|---|---|---|---|
| DTMQ-601 | A definition with nothing to settle. | DTMQ-601; the SQL and DTB-1 both use SUM(Revenue) / SUM(Orders). | The term and the formula are proposed from the request's own words, the formula matches the source SQL and every calculation, and every field is on file. DT-MD-3 matches: "The source SQL holds SUM(Revenue) / SUM(Orders), and DTB-1 uses it too." DT-MD-4 on file: "One row per Day and Region, from sales.DailyRevenue; filtered on Channel <> 'internal'." Proposal: `for the metric owner, approve or change the definition; it is not published or certified`. |
| DTMQ-602 | A calculation that differs. | DTMQ-602; DTB-3 matches the SQL, DTB-6 uses AVG(FirstTimeFixRate). | DT-MD-3 differs: "The source SQL holds SUM(FirstTimeFixRate * Visits) / SUM(Visits), and DTB-6 works it out as AVG(FirstTimeFixRate)." DT-MD-5 blank: "The request names no owner." To settle first: DT-MD-3, DT-MD-5. Proposal: `for the metric owner, a BI calculation works the metric out differently: settle which is right before approving`. |
| DTMQ-603 | No term fits. | DTMQ-603; the glossary holds no term for a stock-out. | DT-MD-1 none fits: "The answer says that none of the 8 choices for the business term fits the metric." DT-MD-6 blank: "No term is proposed, so the glossary gives no description." To settle first: DT-MD-1, DT-MD-6. Proposal: `for the metric owner, no choice fits a part: define that part by hand`. |

- `get_metric_definition_review` with `DTMQ-499` answers 404: "No metric definition request with id DTMQ-499. The reporting and metrics system holds no metric definition request with that id. Nothing else was looked up and nothing was saved."
