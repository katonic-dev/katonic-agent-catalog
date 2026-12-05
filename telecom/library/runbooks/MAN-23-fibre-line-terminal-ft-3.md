# MAN-23 Equipment manual: fibre line terminal FT-3 (simulated)

Larkstone Telecom (simulated). Equipment manual MAN-23, version 4.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## What this manual describes

Describes the fibre line terminal FT-3 as Larkstone runs it: its indicators, power, line ports, optical levels, temperature limits, start-up and software.

## The model

fibre line terminal FT-3.

## Sections

**1.1 What this manual covers.** The fibre line terminal FT-3 as Larkstone runs it, with software versions 5.4 and 5.5. It covers no other model.

**2.1 Indicators on the front panel.** The status light is steady green when the terminal is running, flashing green while it starts up, and red for a fault. Each line port has its own light: green when at least one home line on it is in service, dark when none is.

**2.2 Power unit.** The terminal has one power unit, fed from the cabinet's supply.

**3.1 Line ports.** The terminal has 8 line ports. Each line port serves up to 64 home lines.

**3.2 Optical levels.** A home line works with a received optical power at the terminal between minus 8 and minus 27 dBm. Below minus 30 dBm the terminal marks the line as out of service.

**4.1 Operating temperature.** The terminal works with cabinet air from minus 5 to 50 degrees Celsius. Above 50 degrees Celsius it raises its own high temperature alarm. At 60 degrees Celsius it shuts itself down.

**5.1 Start-up.** After power is applied the terminal takes about 6 minutes to load its software. Home lines come back into service over up to 10 more minutes.

**5.2 Reading the state of the lines.** The line state lists each line port with the number of home lines in service on it and the number out of service.

**6.1 Software versions.** The terminal holds two software versions: the running one and the previous one. An upgrade is confirmed when the terminal has run for 30 minutes on the new version and the number of home lines in service is what it was before.
