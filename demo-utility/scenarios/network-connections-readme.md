## Table row (the connections part of the network system; add its count to the network row)

| network (connection applications) | /network | Applications for a new electricity connection with the documents supplied and the transformer named to supply them, and the connection checklist CL-1 to CL-6 | 5 (get_connection_checklist, list_connection_applications, get_connection_application, list_connection_checks, save_connection_check) |

## Things to know

- The read of an application measures each checklist item: each document supplied (met) or not (not met); the load against the headroom of the transformer named to supply it, rating less peak load (a load exactly equal to the headroom fits); and any electricity usage point the network model holds at the same address, matched word for word ignoring case and punctuation (disagree); each usage point at the address comes with whether it is registered for life support. A usage point of another service at the address is listed and does not count.
- The headroom is measured against the recorded peak load alone; other applications not yet connected are not taken off it.
- A check is a draft; nothing approves a connection, quotes a charge or changes the network model. The network system saves two drafts: the connection check (`save_connection_check`) and the loss review of a month's water balance (`save_loss_review`).
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates.
