## Table row (the permit part of the assets system; add its count to the assets row)

| assets (permit requests) | /assets | Contractors' requests for a permit to work, the isolation records, the contractors' competency records and the permit rules PW-1 to PW-4 | 4 (list_permit_requests, get_permit_request, list_permit_checks, save_permit_check) |

## Things to know

- The read of a request checks each point of isolation (locked off and earthed), the permit holder's authorised person card, each worker's cards against the competencies the work needs (in date on the planned start; a card that expires that day is in date) and the method statement.
- A person whose competency record is not held cannot be told.
- A permit check is a draft; nothing issues a permit or applies an isolation.
