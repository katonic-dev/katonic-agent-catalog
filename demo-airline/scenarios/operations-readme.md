## Table row

| operations | /operations | Operations control: the stations with their slots, curfews and distances, the fleet with its seats and cargo capacity, the flights with their times, status, cause and events, the schedule change requests with their slots, curfews, connections and rotation measured, the cargo bookings with their weight, load, dangerous goods and documents checked, each day's catering uplift measured against the meals ordered, each week's late departures with their delay codes measured against the delay and its events, each day's fuel uplifts reconciled across the litres planned, uplifted and invoiced, the slot series at each slot-coordinated station with their usage this season, the recovery cases of disrupted flights with each option measured, and the cargo enquiries forwarders sent with the cargo tariff, the surcharges and the dangerous goods list | 6 |

## Things to know

- A flight number is the airline's name and a number; a station and an aircraft are an id and a name. The home base is STN-11 Marlow Reach Airport, with a minimum connection time of 45 minutes and a night curfew from 23:30 to 06:00 (a movement at 06:00 is allowed).
- A flight's cause category is what operations control recorded, or empty when none is recorded. The system never decides a cause.
- A delay code is the airline's own, DC-11 to DC-99; DC-99 is miscellaneous and names no cause. A week is read as YYYY-Www, or as `last` for the week before the company's week; a departure 5 minutes or more late is a delay.
- A fuel uplift is reconciled when the invoice is within 1% of the uplifted litres and the uplift within 5% of the planned litres; exactly the share is within it, and an uplift with a figure not on file cannot be told.
- A slot series is kept when the slots operated, with those not operated for a reason that counts as used, are at least 80% of the slots held so far; exactly 80% keeps it. The day of the week is a number, 1 to 7.
- A recovery option is possible when it misses the curfews at both ends and arrives by the end of the crew's duty, exactly the end within it; a swap also needs the seats and hold, and cancel and rebook a later seat for every passenger.
- A cargo quote charges the higher of the actual and the volume weight (the sides times the pieces over 6,000), up to the next whole kilogram, at the rate of the highest weight break reached; a flight has space when its space free is at least the actual weight, exactly enough being enough.
