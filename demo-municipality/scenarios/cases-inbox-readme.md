## Table row

| cases | /cases | The inbox: messages residents send in their own words (MSG-), the route worked out for the matters a reader finds in one, and triages saved as drafts, the residents and premises of the register as the case system reads them, a part of the case system | 9 |

## Things to know

- `get_inbound_message` gives a message as it arrived and nothing more: no service, no resident id, no premises. Reading it is the reader's work.
- `search_case_residents`, `get_case_resident`, `search_case_premises` and `get_case_premises` serve the residents and premises of the city register through the case system, with the registry's vulnerability flag and the open service requests of each, so a reader needs no other connection. They read the same seed as the registry system.
- `work_out_message_routes` takes the matters a reader found and the sender, and gives each matter's routing rules, team, service level and due date, counted from when the message was received with the clock of the service requests. It reads only.
- It also gives the registry flag of the sender, the required details not given, list values not on the list, a depth read in millimetres from the words, the status of an open request named, and every id cited that the system does not hold.
- A missed bin from a sender the registry cannot tell apart gives "route cannot be told", because RR-9 turns on the flag.
- The save is a draft; it refuses a quote not in the message and an id the authority does not hold. Nothing is routed.
- The right answers of the twelve messages are kept with the seed (`seed_cases_inbox.right_answers`) and served by no operation.
- Arrival: `inbound-message` (MSG-7170 onwards, three rotating templates).
