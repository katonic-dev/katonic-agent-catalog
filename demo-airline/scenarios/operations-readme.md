## Table row

| operations | /operations | Operations control: the stations with their slots, curfews and distances, the fleet with its seats and cargo capacity, the flights with their times, status, cause and events, the schedule change requests with their slots, curfews, connections and rotation measured, the cargo bookings with their weight, load, dangerous goods and documents checked, each day's catering uplift measured against the meals ordered, and each week's late departures with their delay codes measured against the delay and its events | 6 |

## Things to know

- A flight number is the airline's name and a number; a station and an aircraft are an id and a name. The home base is STN-11 Marlow Reach Airport, with a minimum connection time of 45 minutes and a night curfew from 23:30 to 06:00 (a movement at 06:00 is allowed).
- A flight's cause category is what operations control recorded, or empty when none is recorded. The system never decides a cause.
- A delay code is the airline's own, DC-11 to DC-99; DC-99 is miscellaneous and names no cause. A week is read as YYYY-Www, or as `last` for the week before the company's week; a departure 5 minutes or more late is a delay.
