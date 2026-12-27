| meter | /meter | Meters, one for each usage point of the network model, and their events: last gasp, power restored, power present, and continuous flow for water meters; the readings of each meter and the read exceptions the validation rules raised, in batches | 10 (3, the 6 of the readings, and the rules for deciding) |

Things to know:

- `get_meter` gives the meter with every event it sent, oldest first, and the usage point from the network model.
- No event from a meter says nothing either way about supply.
- MTR-5116 stays on UP-4116 and MTR-5199 is not held, although work order WO-9010 records the exchange: the disagreement is on purpose for group 2.
- The meters and events only read. The system saves two drafts, the review of a read exception batch (`save_read_exception_review`) and the review of a rollout exception batch (`save_rollout_exception_review`), and makes one change, the outcome a meter data analyst gives a read exception (`settle_read_exception`).
