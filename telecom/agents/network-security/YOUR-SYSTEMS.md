# Network Security: what your systems must give

The simulated operator answers one read of a security alert with the whole case: the log lines of a window around the alert, numbered, with every figure already counted from them, the coverage of each log with its gaps, the equipment with what rests on it, an urgency mark worked out by one fixed rule, and the past security incidents like it, each already compared with the alert. A security monitor or a log store does not. This page lists what that read returns, so that you can see what your own systems hold as they are and what you build in a layer between them and the agent.

Each part is marked one of three ways:

- **Raw**: a record one system holds, returned as it is.
- **Joined**: records of two or more systems put side by side by an id.
- **Computed**: a figure, a mark or a sentence worked out from the records, such as a count, a time between two events, a match or a comparison.

## The operations

| Operation | Effect | In your estate |
|---|---|---|
| `get_security_alert` | Read | SIEM and log collection, with the network and service inventory, a store of usual traffic figures and the security team's register of closed incidents behind it |
| `save_security_writeup` | Draft | A store for drafts that you choose. A SIEM has no write-up draft of its own |

## What `get_security_alert` returns

| Part of the reply | Mark | What it takes |
|---|---|---|
| The alert as the security monitor raised it: id, the time raised, severity, state, whether it was acknowledged, the equipment it is on, its kind and the monitor's own line of detail | Raw | The SIEM's alert record |
| The count of write-up drafts on file | Computed | A count in the draft store |
| The equipment's name, role, site and region, the time written out and the day of the month, with a sentence | Joined | Alert to inventory, by the equipment's id |
| The window: 60 minutes before the alert to 60 minutes after, with both times and a sentence | Computed | A rule on the time the alert was raised |
| The log lines of the window: time, the log it came from, its text, and the fields the log sent (event, source and destination address, account, times written in that minute, a count of addresses or a volume) | Raw | Log collection, asked by the alert and by time |
| A line number on each line, each log in turn and each in the order of its times, with a count | Computed | A numbering the operator adds. The logs send none |
| The sign-ins: the count of failed sign-ins, the first and the last, the minutes they ran over, the peak in one minute, their source addresses, the sign-ins that succeeded and whether one came from an address that failed before, with a sentence | Computed | Counts, sums and time differences over the sign-in log's lines |
| The source addresses each log gives, with the first line of each, and whether the logs give the same address, with a sentence that chooses neither where they differ | Computed | A comparison of the addresses across the logs kept for the alert |
| The connection attempts to other addresses: the count of addresses, the times, the minutes and the most in five minutes | Computed | Sums and a maximum over the flow records |
| The volume sent out, its destinations and times | Computed | A sum over the flow records |
| The volume against the usual figure for that hour: the usual figure, who keeps it and on what basis, the difference and the number of times | Joined, then Computed | The flow records to a store of usual figures, then a difference and a ratio |
| A reading whose log is not kept for the alert: "cannot be told", never zero | Computed | A rule on which logs are kept for the alert |
| The coverage of each log: what it holds, the minutes of the window it covers, every gap with its start, end and minutes, the lines it gave, with a sentence | Computed | A walk of the once-a-minute marks each log sends to log collection. It needs those marks kept |
| The logs with a gap, and the logs not kept for this alert | Computed | Lists over the coverage |
| The equipment as the inventory gives it: name, role, model, site, region | Raw | The inventory record |
| What rests on the equipment: the services, the business customers with their contracts, the home and mobile lines, and what is cut off where it fails | Joined, then Computed | A walk of the topology to the service inventory and the customer record, then counts |
| Up to three past security incidents of the same kind, the same role of equipment first, each whole as the security team recorded it: date, kind, role, what was seen, source address, what it turned out to be | Joined | The alert's kind and role to the register of closed incidents |
| For each past incident: whether the role and the source address are the same as the alert's, with a sentence | Computed | A comparison of two records, log by log where the logs give two addresses |
| The urgency: high, medium or low, the severity, the count of services that rest on the equipment with no second path, the rule in words, with a sentence | Computed | One fixed rule on the alert's severity and on what rests on the equipment. High: critical, or major with at least one service on no second path. Medium: major, or minor with at least one service on no second path. Low: every other alert |

## What the agent takes as given

The agent counts no lines and no minutes. Every count of sign-ins, every peak, every volume and its distance from the usual figure, every gap with its minutes, which past incidents are like the alert, whether an address is the same and the urgency are the system's, and the code steps write every row and every part of the write-up from those fields and their sentences, word for word. The one reading the model makes is whether a past incident's record describes a planned scan, and if so its address, day of the month and hours, each quoted from that record. A code step checks that answer against the record and works out the match with the alert itself. Your layer returns the same figures and marks. Where it does not return the sentences, change the code steps that write the rows and parts to build them from the figures. Where it returns no urgency, work it out in your layer by the same rule, or leave the urgency out of the reply: the code steps add no priority of their own.


## What the save refuses

`save_security_writeup` stores nothing and answers with a reason when:

- a finding's mark is not one of the fixed choices;
- the proposal is not one the read of the alert supports: settle the two source addresses, only where the logs give different ones; settle a gap, a sign-in or a planned scan, only one the read returned, with its figures as the read gives them; read it as soon as the system's urgency mark says, only by that mark;
- a finding has no words, or the first or second part of the write-up is empty;
- a finding's source names a past incident the read of the alert did not give;
- a finding's source names a line number the alert does not hold;
- the system holds no such alert.

Your layer makes the same checks, or the code step before the save does.

## Where the draft is kept

The simulated operator keeps each write-up on the alert, with who wrote it, a time and a version number, and keeps earlier versions. The four parts are stored in order, each under its heading. It leaves the alert's state and whether it is acknowledged as they were, blocks nothing and sends the write-up to nobody. Choose where drafts live in your estate: a table beside the SIEM, or a case note that only a draft may fill. The desk reads them with `list_security_writeups`.

## What reaches the model

One step calls the model. It is given the alert's id, and for each past incident the read returns, its id, date, kind, what was seen and what it turned out to be, as the security team recorded them. No log line reaches the model: no source or destination address of a log line, no account name and no words typed at a sign-in prompt. The equipment, what rests on it, the business customers and the urgency are not sent to it either.


## The largest piece of work

A security case read across the SIEM, log collection and the inventory: numbering the lines of a window, counting every reading from them, working out each log's coverage from its once-a-minute marks, and setting the result against a register of closed incidents with their source addresses and outcomes. A store of usual traffic figures by hour is a second, smaller piece.
