# MAN-22 Equipment manual: aggregation router AR-4 (simulated)

Larkstone Telecom (simulated). Equipment manual MAN-22, version 5.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## What this manual describes

Describes the aggregation router AR-4 as Larkstone runs it: its indicators, power, ports, optical levels, temperature limits, start-up, the restart of its routing process and software.

## The model

aggregation router AR-4.

## Sections

**1.1 What this manual covers.** The aggregation router AR-4 as Larkstone runs it, with software versions 6.2 and 6.3. It covers no other model.

**2.1 Indicators on the front panel.** The status light is steady green when the router is running, flashing green while it starts up, amber for a fault that does not stop traffic, and red for a fault that stops traffic.

**2.2 Power units.** The router has two power units. It runs at full load on one. A failed power unit raises an alarm and can be replaced while the router runs.

**3.1 Ports.** The router has 4 uplink ports of 10 Gbit/s and 24 access ports of 1 Gbit/s.

**3.2 Optical levels.** A port works with a received optical power between minus 3 and minus 18 dBm. The router raises a loss of signal alarm below minus 24 dBm.

**4.1 Operating temperature.** The router works with intake air from 0 to 40 degrees Celsius. Above 40 degrees Celsius at the intake it raises its own high temperature alarm. At 50 degrees Celsius it switches off its line cards to protect them.

**5.1 Start-up.** After power is applied the router takes about 4 minutes to load its software, and up to 3 more minutes to load its routes.

**5.2 Reading the routing state.** The routing state lists each adjacency with its neighbour and its state: starting, exchanging or full. Only full carries traffic.

**5.3 Restarting the routing process.** Wait 5 minutes after the router last came up before restarting the routing process. The restart stops the router forwarding traffic for about 3 minutes. Marked in the record: this step interrupts a service.

**6.1 Software versions.** The router holds two software versions: the running one and the previous one. An upgrade is confirmed when the router has run for 30 minutes on the new version with every adjacency full.
