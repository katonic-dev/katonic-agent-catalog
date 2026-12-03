# Regulatory Monitoring Daily Sweep

Reads the publication feeds of two financial regulators on a clock, works out what is new since its last run, and writes a digest for a compliance officer.

| | |
|---|---|
| Type and form | Workflow, scheduled agent |
| What starts it | A clock, every day at 06:00 Dubai time. A person can also start a run by hand |
| How people meet it | An application: the Regulatory change desk |
| Reads from | Two public regulator feeds. No sign-in, no connector |
| Changes | Nothing. It has no step that acts |
| Website page | [katonic.ai/use-cases/regulatory-monitoring-agent-gap-analysis](https://www.katonic.ai/use-cases/regulatory-monitoring-agent-gap-analysis) |

## What it does

- Reads the FCA news feed and the ECB press feed each time it runs.
- Keeps a copy of each feed from the last run, and compares the new copy with it.
- Writes one section for each regulator. Under it, each new publication with its title, date and link, or the line "Nothing new since the last run."
- Says so when a feed cannot be read, and does not say that nothing is new.
- Says when a run is the first one for a feed, and reports nothing as new.

It is built as a workflow of fixed steps, and code writes the whole digest: see [`workflow/README.md`](workflow/README.md). The shape of the digest is in [`instructions.md`](instructions.md).

## What it does not do

- Change, send or file anything. The digest is the only output.
- Say what a publication means for the bank or what to do about it. That is for the officer.
- Invent a publication. Every item in the digest is a line this run's feed holds and the comparison reports as added; code checks it, and no model writes the digest.
- Act on what the message that starts it asks. No step reads the message.
- Keep the saved copy safe when a feed fails. See "Known limits" below.
- Read sites that need a sign-in. The HTTP step of this platform cannot carry sign-in headers.

## What you set up

- Two feed addresses, on the two HTTP steps (the live ones are in [`agent.yaml`](agent.yaml) under `feeds`). Both must answer from your cluster, not only from your own computer: a regulator's feed can answer an ordinary computer and refuse a cluster. For tests, point both at the simulated bank's test feeds of one series, `/feeds/<series>/fca.xml` and `/feeds/<series>/ecb.xml` (see [`../../../demo-bank/SCENARIOS.md`](../../../demo-bank/SCENARIOS.md), "Regulator test feeds").
- A schedule. The folder sets once a day at 06:00, Dubai time, in [`workflow.yaml`](workflow.yaml).
- An owner team, which the publish step asks for.

No model is needed: the workflow has no model step.

## Build it

Follow [`workflow/README.md`](workflow/README.md), "Build it by hand". [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

## Known limits

- **A failed read spoils the saved copy.** The compare step saves what it is given, when it runs. When a feed cannot be read, its tidy step gives the one line UNREADABLE and the compare step saves that. The digest says the feed could not be read and that the next run that reads it will list every publication as new; that next run lists them all and says why. A branch that skips the compare step when the feed could not be read would stop it, and the workflow has none.
- **The comparison works line by line.** That is why each feed goes through a Code step that writes one line per publication first: the ECB feed has almost no line breaks.
- **The comparison reports at most 50 added lines.** The digest says so when more were added than are listed.
- **A publication that moves in the feed without changing is not new.** A reorder alone gives no added lines. A publication whose title or link the regulator changes is listed as new.
- **The first published run is never a test of change.** It saves a first copy and reports nothing as new.

## Try it

Run the agent by hand from its Run tab and read the digest. To see the state work, run it twice. Against the simulated bank's test feeds, `POST /admin/feeds/<series>/<feed>/publish` adds a publication and `POST /admin/feeds/<series>/<feed>/unreadable?on=true` makes a feed fail; [`tests.yaml`](tests.yaml) gives the five tests.

## Where it stops for a person

The compliance officer reads the digest. Nothing is changed, so there is nothing to approve. What a publication means for the bank is for the officer.
