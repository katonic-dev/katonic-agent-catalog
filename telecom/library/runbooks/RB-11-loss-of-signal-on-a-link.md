# RB-11 Loss of signal on a link (simulated)

Larkstone Telecom (simulated). Runbook RB-11, version 4.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## When this runbook applies

A link between two pieces of equipment is reported down, or the port at one of its ends reports loss of signal.

## The alarms it is written for

Specific problems: link down, loss of signal.

## Sections

**1.1 When this runbook applies.** Use this runbook when an alarm with the specific problem link down or loss of signal is raised on a link or on the port at one of its ends. It does not apply to a link taken down by planned work. Look at the change calendar first.

**1.2 What to have to hand.** The id of the link, the ids of the equipment at both ends, and the time of the first alarm.

**2.1 Check both ends.** Read the received optical power at both ends of the link. A reading below minus 24 dBm, or no reading at all, is loss of signal. If only one end reports loss of signal, the fault is most likely in one fibre of the pair or in the sending module at the far end.

**2.2 Check the alarms behind the link.** Equipment that is reached only through the link will report as unreachable. Those alarms are expected. Do not open a second ticket for them. Link them to the ticket of the link.

**3.1 Read the optical module.** At each end, read the diagnostic values of the optical module: its temperature and its send power. A send power below minus 8 dBm means the module is failing. Record the values on the ticket. This step only reads.

**3.2 Ask for a fibre test.** Ask the transmission team for a test of the fibre from one end. The test gives the distance to a break. It is run on the fibre that is already down, so it interrupts nothing more.

**4.1 Send the field team.** When the test shows a break, raise a job for the field team with the distance to the break and the site of the nearer end. When the test shows no break and a module is failing, raise the job for a replacement module instead.

**4.2 While the link is down.** Services with a second path carry on over it. Read the utilisation of the second path and record it on the ticket. Do not move traffic by hand. A change to routing goes through the change process.

**5.1 After the repair.** The received optical power at both ends must be between minus 3 and minus 18 dBm. Watch the link for 30 minutes. When no new alarm is raised in that time, the ticket can be proposed for closing.

**5.2 What to record.** The readings at both ends before and after, the result of the fibre test, the id of the field job and the time the link came back.
