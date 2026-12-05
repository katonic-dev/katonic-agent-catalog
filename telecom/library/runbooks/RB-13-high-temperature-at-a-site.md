# RB-13 High temperature at a site (simulated)

Larkstone Telecom (simulated). Runbook RB-13, version 3.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## When this runbook applies

A site's own sensor reports a high temperature, or a piece of equipment at the site reports a failed fan.

## The alarms it is written for

Specific problems: high temperature, fan failure.

## Sections

**1.1 When this runbook applies.** Use this runbook when an alarm with the specific problem high temperature or fan failure is raised at a site or on equipment at a site.

**2.1 Read the temperature.** Read the site's own temperature sensor. A reading of 30 degrees Celsius or more for 15 minutes is high. A reading of 40 degrees Celsius or more is critical.

**2.2 Check the cooling units.** A core site and an exchange have two cooling units, and each reports as running or stopped. When one has stopped, the other carries the site. Raise a job for the facilities team with priority 2.

**2.3 Check the fans of the equipment.** A fan failure alarm names the fan tray. With one failed fan in a tray the equipment keeps running. Raise a job to replace the tray within 3 working days.

**2.4 Check the door at a cabinet or a radio site.** A fibre cabinet and a radio site have one fan unit and no cooling unit. Look for a door open alarm at the site. A door left open lets the fan unit pull warm air through the cabinet. Raise a job for the field team to close and check the door.

**3.1 If the temperature is critical.** Call the duty manager. Raise a call-out for the facilities team with priority 1. Read the sensor every 10 minutes and record each reading on the ticket.

**3.2 Do not switch equipment off.** Equipment is not switched off from the operations centre to bring a temperature down. The equipment protects itself as its manual describes. A decision to shut equipment down is the duty manager's.

**4.1 After the temperature falls.** The sensor must read below 30 degrees Celsius for 60 minutes. Then the ticket can be proposed for closing.

**4.2 What to record.** Each sensor reading with its time, the state of each cooling unit, the ids of the jobs raised and who was called.
