## Table row

| cases | /cases | Review files: the cover and pages a reviewing officer reads (RVF-), the dates, deadline and gaps worked out for a file, and summaries saved as drafts, a part of the case system | 8 |

## Things to know

- `get_review_file` gives a file's cover and the list of its pages with no text; `get_review_page` and `read_review_pages` give the text as filed. None of them marks a page or says whether it belongs on the file.
- `work_out_review_figures` takes the events a reader found, each with its page and the date as the page writes it, and gives each date read, the events in date order, the day the request counts as received, the due date 20 working days after, the working days left, the gaps the records team logged, the registry's flag and every id not held. It reads only.
- The save is a draft; it refuses a page the file does not hold and a quote that is not on a page the row cites. Nothing is decided.
- The right answers of the six files are kept with the seed (`seed_cases_review.right_answers`) and served by no operation.
- Arrival: `review-file-ready` (RVF-9470 onwards, three rotating templates).
