## Table row

| records | /records | The retention schedule RS-1 to RS-7, also as text, and the file series the authority keeps (FSR-), each with its files (RCF-), a sample of each file's pages, the legal holds, the dates worked out for a reading and classifications saved as drafts | 14 |

## Things to know

- `get_retention_check` gives one whole series in one call: for each file the day it falls due and its standing on the day of the check. `get_file_series` gives the series as kept.
- On a limit: a file falls due on the same date the given years after the day it was closed, and a file that falls due on the day of the check is due.
- A file under a legal hold stands as on hold, and so does a file that an open information request or ombudsman enquiry names; a series with no class stands as cannot tell. The save is a draft; nothing destroys, transfers or reviews a record.
- `get_series_files` gives a series with each file's label and dates as recorded and no text; `get_file_sample` and `read_file_samples` give each file's sample pages as filed; `get_retention_schedule_text` gives the schedule as text, class by class; `list_legal_holds` the holds as recorded. None of them classifies or marks a file.
- `work_out_retention_figures` takes, for each file, the class a reader puts it under with the trigger date as the page writes it, and gives each date read, the end of each period and whether it has passed, the class that governs a file of two kinds, the holds, the labels that name another class, a standing for each file and every id not held. It reads only.
- The save of a classification is a draft; it refuses a class the schedule does not hold, a page or a file not of the series and a quote that is not on a page or in a class the row cites. The right answers of the eight series are kept with the seed (`seed_records_files.right_answers`) and served by no operation.
