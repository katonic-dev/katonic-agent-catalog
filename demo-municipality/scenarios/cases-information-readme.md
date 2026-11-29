## Table row

| cases | /cases | Information requests (FOI-) with the records held that answer them (DOC-), the exemptions EX-1 to EX-8 and the deadline rules IR-1 to IR-4, a part of the case system | 7 |

## Things to know

- `get_information_request_review` gives one whole information request in one call; what the system worked out sits under `added_by_the_authority`. `get_information_request` gives the request as received.
- The deadline uses the clock of the service requests: after 17:00, a weekend day or a holiday of Meridia moves the day the request counts as received; 17:00 exactly does not. Charter Day, 16 Nov 2026, falls inside the counts of FOI-6303 and FOI-6305.
- On a limit: a request due on the day of the review has 0 days left and is not overdue; exactly 18 hours is within the cost limit; a publication date on the 84th day is within EX-5.
- Not held is never a refusal: no exemption is applied, and the reply names another body where a search note names one.
- The save is a draft; nothing releases or refuses a record.
- Arrival: `information-request` (FOI-6370 onwards, records from DOC-6480, three rotating templates).

## Where the built service differs from government/spec/03-grants-and-procurement.md

- The reads have more operations around them. Corrected sentence: "**Reads.** `get_information_request_review` (and `get_information_request`, `get_information_request_rules`, `list_information_requests`, `get_record_held`)." The save has a list of its drafts, `list_information_request_reviews`. The path parameter is `information_request_id`, apart from the service requests' `request_id`.
- The data may not name a weekday, so FOI-6304 is "counted from 30 Nov 2026" and its receipt is "on a weekend day", where the area file says "Monday" and "a Saturday"; FOI-6306 is "counted from 26 Nov 2026".
- FOI-6303's note naming the Meridia Ports Board is a note the search left on the request (from the procurement system), not a record held: the request holds no record.
- DOC-6440's publication date is held as a time, 23 Feb 2027 at 09:00 (day -85), set on 1 Oct 2026 (day 60), so that the test that builds the data for other dates does not find the bare date held by other systems' records.
- The IR-1 text held in the data says "a weekend day" where the area file says "a Saturday, a Sunday", since the data may not name a weekday.
- FOI-6310 was answered on 16 Oct 2026 (day 45); added plain record DOC-6471, the reply to FOI-6310.
