## Table row

| cases | /cases | Information requests (FOI-) with the records held that answer them (DOC-), the exemptions EX-1 to EX-8 and the deadline rules IR-1 to IR-4, a part of the case system | 7 |

## Things to know

- `get_information_request_review` gives one whole information request in one call; what the system worked out sits under `added_by_the_authority`. `get_information_request` gives the request as received.
- The deadline uses the clock of the service requests: after 17:00, a weekend day or a holiday of Meridia moves the day the request counts as received; 17:00 exactly does not. Charter Day, 16 Nov 2026, falls inside the counts of FOI-6303 and FOI-6305.
- On a limit: a request due on the day of the review has 0 days left and is not overdue; exactly 18 hours is within the cost limit; a publication date on the 84th day is within EX-5.
- Not held is never a refusal: no exemption is applied, and the reply names another body where a search note names one.
- The save is a draft; nothing releases or refuses a record.
- Arrival: `information-request` (FOI-6370 onwards, records from DOC-6480, three rotating templates).
