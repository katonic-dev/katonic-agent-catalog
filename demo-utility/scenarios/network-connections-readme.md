## Table row (the connections part of the network system; add its count to the network row)

| network (connection applications) | /network | Applications for a new electricity connection with the documents supplied and the transformer named to supply them, and the connection checklist CL-1 to CL-6 | 5 (get_connection_checklist, list_connection_applications, get_connection_application, list_connection_checks, save_connection_check) |

## Things to know

- The read of an application measures each checklist item: each document supplied (met) or not (not met); the load against the headroom of the transformer named to supply it, rating less peak load (a load exactly equal to the headroom fits); and any electricity usage point the network model holds at the same address, matched word for word ignoring case and punctuation (disagree); each usage point at the address comes with whether it is registered for life support. A usage point of another service at the address is listed and does not count.
- The headroom is measured against the recorded peak load alone; other applications not yet connected are not taken off it.
- A check is a draft; nothing approves a connection, quotes a charge or changes the network model. `save_connection_check` is the network system's only POST: the network is no longer read-only.
- Arrivals: `connection-application` adds NC-8151 onwards from three rotating templates.

## Where the built service differs from utilities/spec/03-assets-and-compliance.md

- Agent 12, Reads: the service also has `get_connection_checklist` and `list_connection_applications`. Corrected sentence: "**Reads.** `get_connection_application` (and `get_connection_checklist` for the six items): ..."
- The checklist: "CL-1 proof of ownership or the owner's consent; CL-2 site plan; CL-3 load schedule; CL-4 electrical contractor's certificate; CL-5 the load fits the headroom; CL-6 the premises is not already connected."
- NC-8102: "250 kVA, TX-612 (headroom 80 kVA): over by 170 kVA".
- NC-8103: "A shop at 14 Weir Lane, 40 kVA, TX-633 (headroom 125 kVA). The electrical contractor's certificate is missing".
- NC-8104: "11 Brook End, 20 kVA, TX-653, where the model holds the electricity usage point UP-4116 (and the water usage point UP-4127, which does not count)".
- NC-8105: "A workshop at Unit 3, Brook End Yard, 114 kVA, TX-653 (headroom 114 kVA)".
