# Note for README.md: Backup Failure Review

Things to know

- `get_backup_report_review` gives one backup report whole with each configuration item of its backup set measured. A run that failed is failed and one that did not start is missed; a configuration item with no good backup for 2 nights or more is overdue; one whose run ended well but with no restore test that passed within 92 days has a restore test due; a run that completed with warnings is a case the rules hold nothing for.
