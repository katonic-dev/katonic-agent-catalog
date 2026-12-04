# Note for README.md: Security Shift Handover

Things to know

- `get_shift_handover` gives one shift whole with each item measured at the handover: overdue, no owner, due this shift, open or closed. A deadline exactly eight hours after the handover counts. `save_handover_note` saves a draft for the incoming shift lead and changes nothing else. `POST /admin/simulate/shift-ended` adds a shift from SESH-9791.
