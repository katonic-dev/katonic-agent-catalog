# Note for README.md: Control Monitoring Exceptions Digest

Things to know

- `get_monitoring_digest_review` gives one monitoring digest whole, one line for each check. A check failed or drifted when its run of the day recorded so; with no run on the day it did not run, and is not passed. The last good result is the last pass before the day. Where a check failed or drifted, the line gives a ticket drafted for the control's owner, not raised, unless an issue is already open for the control. `POST /admin/simulate/monitoring-digest` adds a digest from RXD-4901.
