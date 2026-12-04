# Note for README.md: Risk Self-Assessment Pre-Read

Things to know

- `get_self_assessment_review` gives one open self-assessment whole with the pre-read worked out, one line for each risk of the unit. What changed counts the records after the day of the last self-assessment; a record of that day was in it, and a reading at its threshold is not over it. The register's gaps are an owner the register does not hold, a review more than 365 days old, a risk with no control and two risks of the unit with the same title words. A review that falls due on the day of the pre-read is not yet overdue. `POST /admin/simulate/self-assessment` adds a self-assessment from RXW-3901.
