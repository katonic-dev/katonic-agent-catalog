## Table row

| cases | /cases | Residents' service requests and complaints in Open311 words with the service definitions, the routing rules RR-1 to RR-9 and their service levels, the clock and due dates, the team's work records, replies sent (RPL-) and draft replies, residents' contact preferences, information requests with the records held and the exemptions EX-1 to EX-8 (group 3), and the service guide SG-1 to SG-40 | 16 (8 requests and triage, 6 replies, 2 service guide) |

## Things to know

- `get_request_triage` and `get_reply_case` each give one whole case in one call; what the system worked out sits under `added_by_the_authority`, beside the authority's own stage of the request. `get_service_request` gives the request as received.
- The clock: a request at 17:00 exactly counts from the day of receipt; 17:01 and later, a Saturday, a Sunday or a holiday of Meridia move it to the next working day. Charter Day, 16 Nov 2026, falls inside the count of REQ-6122.
- Two rules matching give "two rules match and the rules give no order"; none gives "no routing rule matches this request". RR-9 takes the place of RR-1.
- Every save is a draft with earlier versions kept. The one change, `send_case_reply`, is held for the team leader: it needs `sent_by` and a saved draft (409 otherwise) and closes nothing.
- A saved draft reply takes the next free id from RPL-6221; once sent it is a reply record under that id.
- The service guide is served as records and written as documents in `government/library/service-guide/` from the same texts (`tools/make_service_guide_documents.py`, kept in step by `tests/test_service_guide_documents.py`).
- Arrivals: `service-request` and `case-ready-for-reply`, each adding a request from REQ-6170 upward from three rotating templates.
- The system is built in parts (`cases`, `cases_replies`, `cases_guide`), so group 3 can add its information requests as a part of its own; `seed_cases.day_counted_from` is the same clock as IR-1.

## Where the built service differs from government/spec/02-citizen-services.md

- The reads have more operations around them. Corrected sentences: agent 1 "**Reads.** `get_request_triage` (and `get_service_request`, `list_services`, `get_service_definition`, `get_routing_rules`). `list_service_requests` finds a request." `list_service_requests` is a GET, so its summary carries no "(reads only)". Agent 2 "**Reads.** `get_reply_case` (and `get_reply`, `get_contact_preference`)". Each save has a list of its drafts: `list_request_triages`, `list_case_reply_drafts`.
- Arrivals: the arrival that starts Citizen Correspondence Reply is `case-ready-for-reply`, as the area file names it; it adds a closed request with its work done, from REQ-6170 upward like `service-request`.
- REQ-6104's lamp post is NG-30, the lamp post outside 30 Beacon Road. The data may not name a weekday, so the clock sentences say "on a weekend day" where the area file says "a Sunday" or "a Saturday".
- REQ-6122: the work records of the visit are on REQ-6131, the request complained of; the reply case of the complaint gives them first, each with its request id. The record "visit not carried out" was made on 13 Nov 2026 at 08:30 and names the visit of 12 Nov 2026 from 18:00 to 20:00.
- REQ-6123: the supervisor's recheck is booked for 1 Dec 2026 from 09:00 to 12:00.
- REQ-6131 was received on 9 Nov 2026 at 10:40 and is due 17 Nov 2026.
- The sections the area file gives by title only (SG-5, SG-6, SG-9 to SG-12, SG-15 to SG-17, SG-19, SG-20, SG-24, SG-29, SG-30, SG-36 to SG-40) have short texts of their own. None speaks of a bulky waste reduction, of licence fee instalments or of a visitor permit price.
- Added plain record: contact preference CPF-3193 (RES-3193, email).
- The Q&A question about HAA-7103 is written "I applied for hardship assistance a few days ago, HAA-7103. Will I get it?" on SCENARIOS.md, which may hold no word that counts time. The agent's test may keep the area file's words.
