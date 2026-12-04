# Note for README.md: Cloud Cost Anomaly Note

Things to know

- `get_cost_report_review` gives one daily cost report whole with each cost line it lists measured. A cost more than 25% and USD 20 or more above the average of the 14 days before breaks its range; a deployment that touched resources of the cost centre, made on the day or in the 2 days before, or a change of a resource's cost centre tag to it, made on the day or the day before, matches it; a line with a cost on fewer than 14 of the days before is a case the rules hold nothing for. The note goes to the manager of the cost centre, or to the owner of the account where the line carries no cost centre tag.
