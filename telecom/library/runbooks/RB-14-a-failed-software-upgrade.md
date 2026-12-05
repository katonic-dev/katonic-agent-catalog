# RB-14 A failed software upgrade (simulated)

Larkstone Telecom (simulated). Runbook RB-14, version 5.

> Larkstone Telecom is simulated, and so is this document. It is written for demonstration. Nothing here describes a real operator, a real network or real equipment, and nothing here is an instruction for real equipment.

## When this runbook applies

A software upgrade carried out under an approved change reports that it failed, or the equipment does not come back after it within the start-up time its manual gives.

## The alarms it is written for

Specific problems: software upgrade failed.

## Sections

**1.1 When this runbook applies.** Use this runbook when an alarm with the specific problem software upgrade failed is raised, or when equipment under an upgrade has not come back within the start-up time its manual gives. The upgrade must be part of an approved change. Have the id of the change to hand.

**2.1 Read what the equipment is running.** Read the running software version and the previous version the equipment holds. There are three outcomes. The new version is running: the upgrade was applied. The old version is running: the upgrade was not applied and the equipment works as before. Neither can be read: the equipment has not come back.

**2.2 Tell the engineer named on the change.** Tell the engineer named on the change which of the three outcomes was found, before any further step.

**3.1 The old version is running.** Stop. Record the outcome on the change. A second attempt in the same maintenance window needs the word of the change manager.

**3.2 The new version is running with faults.** Record each fault with its alarm id. Whether to roll back is decided by the engineer named on the change, who follows the rollback plan attached to the change. This runbook holds no rollback steps.

**3.3 The equipment has not come back.** Wait for the start-up time the manual gives for the model. Then, for a router, use runbook RB-12. For other equipment, raise a job for the field team to attend the site.

**4.1 Keep inside the window.** The work, with any rollback, must end inside the maintenance window. When it cannot, tell the duty manager no later than 30 minutes before the window ends.

**4.2 What to record.** The versions read, the outcome, who was told and at what time, and the ids of any jobs raised.
