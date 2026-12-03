## Table row

| freight | /freight | Shipments with their events and exceptions, the customer contracts and EX-1 to EX-9; carrier contracts with their rate cards, carrier invoices and AU-1 to AU-9; proofs of delivery, disputes and PD-1 to PD-8; driver duty records with logs, licences, medical certificates, vehicle inspections and defects, and FL-1 to FL-9; cycle counts of the distribution centre and WC-1 to WC-6 | 33 |

## Things to know

- Four reads give a whole case each: `get_shipment_exception_triage`, `get_carrier_invoice_audit`, `get_delivery_dispute_review` and `get_driver_and_vehicle_check` (one day of the fleet plan, by `check_date`: a date, today, empty or -, or a duty record id; `parts=measures` leaves out the working of each duty record, so that the read of a busy day stays short). Each gives `rule_measures` with a standing in the words of the area file's marks and `proposal_the_rules_give`. The MCP read is `get_shipment` (parameter `shipment_id`).
- `get_cycle_count_review` gives a cycle count whole with WC-1 to WC-6 measured, and `save_cycle_count_review` saves its draft.
- Five saves are drafts (`save_exception_triage`, `save_carrier_invoice_audit`, `save_delivery_dispute_review`, `save_driver_and_vehicle_check`, `save_cycle_count_review`). There is no change: the agents of the freight and fleet desk prepare and a named officer decides outside the service.
- Every clock runs from an actual event. An estimated time is shown as an estimate and never makes a shipment late. Where two records give different times (the carrier's event feed and the driver's handheld; the handheld and the site's gate log; the delivery event and the tracker), the read gives the figures and the route or answer by each, and neither is chosen.
- Money is to the cent, rounded half up; a line's tolerance is the higher of USD 10.00 and 2.0% of its expected amount, compared exactly, and a variance on it is within. A rate card is in force from its first day to its last, both included, and prices a line by the shipment date, the day of the actual collection.
- The driver check reads the records as they stood at 05:00 on its date. Driving is counted from the log's driving entries only; a gap of 30 minutes or more is neither driving nor rest, and only FL-3 turns on it (the rest without and with the gap).
- The register holds group 3's customers PTY-1170 to PTY-1185 and the driver DRV-640 Ulla Brenner. The freight system reads the terminal's container ILVU 400377 0 and its declaration DGD-5227 with `.get`, so it works while the terminal is a stub.
