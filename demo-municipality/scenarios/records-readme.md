## Table row

| records | /records | The retention schedule RS-1 to RS-5 and the file series the authority keeps (FSR-), each with its files (RCF-) | 6 |

## Things to know

- `get_retention_check` gives one whole series in one call: for each file the day it falls due and its standing on the day of the check. `get_file_series` gives the series as kept.
- On a limit: a file falls due on the same date the given years after the day it was closed, and a file that falls due on the day of the check is due.
- A file under a legal hold stands as on hold, and so does a file that an open information request or ombudsman enquiry names; a series with no class stands as cannot tell. The save is a draft; nothing destroys, transfers or reviews a record.
