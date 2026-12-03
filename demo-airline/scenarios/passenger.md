## Passenger (system: passenger)

The passenger system of Wrenmoor Airways. It holds the bookings, each with its lead passenger, how many passengers it holds, the flights of the journey in order and any rebooking operations control's rebooking desk recorded after a disruption. Nothing in it rebooks, refunds or pays anyone.

### Bookings

BKG-5101 to BKG-5142 are the bookings on the disrupted flights of Flight Disruption Summary, in the operations section above. Each rebooking names the flight it was rebooked from, the flights it was rebooked onto and the seats confirmed. `get_booking` reads one booking; `list_bookings` lists them by flight. An id not held answers 404 with the id written out.
