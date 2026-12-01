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
