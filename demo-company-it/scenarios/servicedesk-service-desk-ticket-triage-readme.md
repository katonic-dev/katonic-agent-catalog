# Note for README.md: Service Desk Ticket Triage

Things to know

- `get_ticket_triage_question` gives a new ticket's own words (kind, title, description) and the closed lists for the category, the impact and the urgency, and names no person. `get_ticket_triage_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the ticket, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. The priority comes from the matrix for a proposed impact and urgency, and the group from a proposed category; otherwise each is not worked out. The new tickets SDT-4701 to SDT-4706 hold no configuration item and no group, so no other part counts them. `POST /admin/simulate/ticket-raised` raises a new ticket from SDT-4901.
