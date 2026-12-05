# RB-12 A router that will not rejoin the network (simulated)

Larkstone Telecom (simulated). Runbook RB-12, version 6.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## When this runbook applies

A router is powered and its links are up, and it does not form its routing adjacencies with its neighbours or is reported unreachable.

## The alarms it is written for

Specific problems: routing adjacency lost, node unreachable.

## Sections

**1.1 When this runbook applies.** Use this runbook when an alarm with the specific problem routing adjacency lost or node unreachable is raised on a router that has power. A router with no power is a power fault: use runbook RB-15. A router whose links are down is a link fault: use runbook RB-11 first.

**1.2 What to have to hand.** The id of the router, the ids of its links to the core, and the time of the first alarm.

**2.1 Check that the router can be reached.** Test the router's management address from both core routers. A router that answers from one core router and not from the other has a fault on one link. A router that answers from neither is treated as a power or link fault.

**2.2 Check the links.** Read the state of each link of the router at both ends. If a link is down, use runbook RB-11 for that link before any further step here.

**2.3 Check for a recent change.** Look in the change records for a change carried out on the router in the 7 days before the first alarm. If one was carried out, tell the engineer named on that change before any further step.

**3.1 Read the routing state.** List the router's adjacencies with the state of each. An adjacency that stays in its starting state for more than 2 minutes has a problem: settings that do not match at the two ends, or a path that is blocked. Record the list on the ticket.

**3.2 Wait before a restart.** Wait 10 minutes after the router last came up, or after its last configuration change, before restarting the routing process. A router that is still loading its routes looks stuck and is not. A restart inside the 10 minutes starts the loading again from the beginning.

**4.1 Get agreement to restart.** A restart of the routing process is agreed by the duty manager first. Outside a maintenance window it also needs an emergency change, raised by the engineer who will carry it out.

**4.2 Restart the routing process.** Restart the routing process on the router. This interrupts every service that passes through the router, for about 3 minutes on an aggregation router. Services with a second path that does not pass through the router carry on. Marked in the record: this step interrupts a service.

**4.3 If the restart does not help.** Do not restart a second time. Hand the ticket to the routing team with the list from section 3.1, read before and after the restart.

**5.1 After the router rejoins.** Every adjacency must be in its full state. Watch the router for 30 minutes. When no new alarm is raised in that time, the ticket can be proposed for closing.

**5.2 What to record.** The adjacency lists, who agreed the restart and at what time, the id of the emergency change if one was raised, and the time the router rejoined.
