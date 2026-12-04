# Note for README.md: Penetration Test Finding Tracker

Things to know

- `get_test_report_findings` gives one report whole with each finding measured: no owner, retest failed, overdue, ready for retest, open or closed. A finding due on the day of the review is not overdue. `save_finding_tracker` saves a draft for the vulnerability management lead and changes nothing else. `POST /admin/simulate/test-report-received` adds a report from SEPT-991.
