## Table row

| council | /council | Agenda items (AGI-) with the council paper rules CP-1 to CP-7 and the committees with what each may decide, and public consultations (CST-) with their themes and responses (CSR-) | 6 |

## Things to know

- `get_council_paper_check` gives one whole agenda item in one call; what the system worked out sits under `added_by_the_authority`. `get_agenda_item` gives the report author's file as kept.
- On a limit: a key decision spends USD 500,000.00 or more; exactly 28 days on the forward plan is met; a paper is published at least 5 clear working days before the meeting, the day it is published and the day of the meeting not counted, with the holidays of Meridia passed over.
- Setting a fee or charge, adopting the budget and adopting a plan of the policy framework are reserved to Full Council: CP-1 is not met when another committee is asked to take one.
- An item with no meeting date stands as cannot tell under CP-7. The save is a draft; nothing publishes a paper.
- `get_consultation_for_summary` gives a consultation with its themes, the responses that count (received on or before the closing day) and the late ones. The system never reads a response: which theme it raises is the reader's. A response received on the closing day counts.
