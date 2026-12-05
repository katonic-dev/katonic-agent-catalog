# Network Optimization: what your systems must give

The simulated operator answers one read of a region with every link as a whole record: the capacity record, every measure already worked out from the traffic readings (the busy-hour average, the growth by week, the weeks until the threshold, the peak), a standing, the other path with its own figures, and the links ranked by headroom. A performance monitoring system holds counters by the hour. It does not fit a line through eight weeks, and it does not know which link is the other path. This page lists what the reads return, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `list_links_by_headroom` | Read | Performance monitoring and capacity planning records, with the outage record and the network inventory behind them. It takes the day of the list |
| `get_link_utilisation` | Read | Performance monitoring, kept by the hour for seven days and by the day for ninety |
| `get_capacity_record` | Read | Capacity planning records, with the network inventory and performance monitoring behind them |
| `save_capacity_recommendation` | Draft | A store for drafts that you choose. A capacity planning tool may have a place for proposals, or may not |

## What `list_links_by_headroom` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| For each link, the capacity record: id, the link, name, region, the equipment at its two ends, capacity in Gbit/s, the planning threshold of 80 percent | Raw | The capacity planning record |
| For each link: the busy-hour average of the last seven days, the hours over the threshold, the busy-hour readings left out | Computed | An average and a count over the hourly readings, leaving out hours marked by an outage |
| For each link: the eight weekly busy-hour averages, oldest first | Computed | Averages over ninety days of daily readings |
| For each link: the growth in points a week, the weeks until the threshold, and the working in a sentence | Computed | A straight line through the eight weekly averages |
| For each link: the headroom in points, the load, the threshold and the headroom in Gbit/s | Computed | The threshold less the average, and the same against the capacity |
| For each link: the standing (heading for congestion, over the threshold, within, cannot be told) with a sentence | Computed | A rule on the average, the threshold and the weeks until it |
| For each link: the peak of the last seven days with its hour, and where that hour carries an outage mark, the outage's id and the highest hour outside it | Joined, then Computed | The readings to the outage record by hour, then a maximum |
| For a link with readings absent: the days and dates absent, no figures, and the reason the standing cannot be told | Computed | A check of which days have no readings. An absent reading is not zero |
| For each link: the other path the capacity record names, with that link's own average, standing, room under its threshold, growth and weeks, and a sentence with how far this link is over | Joined, then Computed | The capacity record to the other link's record, then the same measures for it |
| The rank of each link by headroom, least first, links with readings absent last | Computed | A sort on the headroom |
| The links at risk, over the threshold, heading for congestion, that cannot be told, over the watch level of 60 percent, and the highest busy-hour average | Computed | Lists over the standings and averages |
| Whether nothing is at risk, and a sentence on the region | Computed | Written from the lists |
| The count of saved recommendations for the region | Computed | A count in the draft store |
| The rules: the threshold, the standing rule, the weeks that count as heading for congestion | Raw | Fixed figures of the operator's planning policy |
| The day of the list, and whether a list is held for it: the operator date alone | Computed | A rule on the date. For another day no link is listed and the sentence says no list is held for that day |

## What `get_link_utilisation` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The link's id, name, region, capacity and the measure the readings are of | Raw | The capacity planning record |
| The hourly readings of the last seven days, 24 utilisation figures a day | Raw | Performance monitoring |
| The daily readings of the last ninety days: busy-hour utilisation, highest hour, loss and latency | Raw | Performance monitoring. It needs a daily roll-up kept for ninety days |
| The days whose readings never arrived, marked absent with no figures | Computed | A check of which days have no readings |
| The outage marks on the readings: the outage's id, the resource it was on, the hours it marks | Joined | Readings to the outage record by time |
| Every measure of the link, as in the list above | Computed | The same calculations over the same readings |
| The definitions of each measure and the standing rule | Raw | Fixed text of the operator |

## What `get_capacity_record` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The capacity record: id, the link, name, region, the equipment at its ends, capacity, the planning threshold | Raw | The capacity planning record |
| The busy-hour average, the load and the threshold in Gbit/s, the headroom in points and Gbit/s, the standing | Computed | The measures against the capacity |
| The other path with its own figures, and a sentence with how far this link is over | Joined, then Computed | The record's other path to that link's readings |
| Every measure of the link without the series | Computed | The same calculations as above |
| The count of saved recommendations that name the link | Computed | A count in the draft store |
| The threshold rule, the standing rule and the definitions | Raw | Fixed text of the operator |

## What the agent takes as given

The workflow counts nothing. Every average, growth, number of weeks, headroom, peak and standing, the rank of the links and the lists of links at risk are the system's, and the code step writes every row from those fields and the system's sentences. What a row recommends follows from the standing and from the other path's standing and room. The workflow reads only `list_links_by_headroom`. The two reads of one link are for a later question about it. Your layer returns the same figures and standings. Where it does not return the sentences, change the code step that writes the rows to build them from the figures.

## What the save refuses

`save_capacity_recommendation` stores nothing and answers with a reason when:

- a row's mark is not one of the four standings, a row names no link, or the summary is empty;
- the region is not one of the operator's;
- a row names a link the system holds no readings for;
- one link is named in two rows;
- the proposal is not the one the marks of the rows call for, the first that holds: look first at the links over the threshold, where a row is over the threshold; plan for the links heading for congestion, where a row is heading for congestion; check why the readings are missing for the links that cannot be told, where a row cannot be told; otherwise nothing to act on: every link is within.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each recommendation under its region, with who wrote it, a time and a version number, and keeps earlier versions. Beside it, it records its own standing for each link named, any row whose mark differs from it and any link outside the region, and saves the row as written. It changes no reading and no capacity record, and no change request follows from it. Choose where drafts live in your estate: a table beside the capacity planning records, or the tool the capacity planning team already uses. The team reads them with `list_capacity_recommendations`.

## What reaches the model

No step calls the model. The workflow takes the region and the day from the message, reads the links, and writes every row and the reply in code.

## The largest piece of work

A capacity measures service over performance monitoring: the busy-hour average with outage hours left out, eight weekly averages from a daily roll-up, the line through them and the weeks until the threshold, and a standing for each link. It also needs each link's other path held in the capacity records, and outages recorded against the readings by hour.
