| meter | /meter | Meters, one for each usage point of the network model, and their events: last gasp, power restored, power present, and continuous flow for water meters; the readings of each meter and the read exceptions the validation rules raised, in batches | 8 (3, and the 5 of the readings) |

Things to know:

- `get_meter` gives the meter with every event it sent, oldest first, and the usage point from the network model.
- No event from a meter says nothing either way about supply.
- MTR-5116 stays on UP-4116 and MTR-5199 is not held, although work order WO-9010 records the exchange: the disagreement is on purpose for group 2.
- The meters and events only read; the readings part adds the one draft, the review of a read exception batch.

Where the built service differs from `utilities/spec/01-outage-and-field.md`, with the corrected sentence:

- None for the cases. Added: "The meter events of OUT-7004 and OUT-7007 (last gasp and power restored) and one continuous flow event from MTR-5123 are held as plain records."
