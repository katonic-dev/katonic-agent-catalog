## Things to know

- `get_member_enquiry` gives an enquiry as the councillor wrote it, with the member's ward and declared interests (DIN-) and the consents of constituents on file for that member (MCN-); with `with_earlier` and `with_protocol` it adds the earlier enquiries with their replies and the protocol MEP-1 to MEP-8. `list_earlier_member_enquiries` and `get_member_enquiry_protocol` give those on their own. The requests and the service guide are read with the existing operations.
- `work_out_member_enquiry_figures` takes the questions a reader found, each with its records and its constituent, and gives the reply's due date and working days left, each request's due date, days past it, work done, visit booked, ward and any declared interest in its premises, each constituent's consent for this member, the earlier enquiries and every id not held. It reads only.
- The save is a draft of the briefing and the reply together; it refuses an id not held, a quote not in a record the row names, and a reply paragraph resting on a request of a constituent with no consent for this member on file. Nothing is sent.
- The right answers of the eleven enquiries are kept with the seed (`seed_cases_member_enquiries.right_answers`) and served by no operation.
- Arrival: `member-enquiry` (MEQ-8670 onwards, three rotating templates).
