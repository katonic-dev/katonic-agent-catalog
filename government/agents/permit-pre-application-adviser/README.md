# Permit Pre-Application Adviser

Answers a person who plans building work or a change of use, before any application is made. The person describes the project in their own words: an extension, a fence, a sign, a loft conversion, a cafe in a shop, a business run from home. The agent asks only the questions the answer needs, finds the address in the register, reads the zoning rules, the building rules and the permit guide, and says which permits and licences apply, which do not and why, what to send for each, the fee and the usual time. Every statement carries the words of the section it rests on, quoted. The licensing system works out every size, distance, fee and time from what the person gave. The agent can save the advice as a draft note for the planning desk. It never says a permit will be granted, never says no permit is needed where the rules are silent or a fact is missing, gives no legal advice, and decides nothing.

| | |
|---|---|
| Type and form | Conversational, answering agent |
| What starts it | A question from a person who plans building work or a change of use, before an application is made |
| How people meet it | Chat |
| Model tier | Reasoning, with tool calling |
| Reads from | The authority's licensing system: the zoning rules ZR-1 to ZR-10, the building rules BR-1 to BR-9, the permit guide PG-1 to PG-10, and the premises of the register by address |
| Changes | One draft: a pre-application note for the planning desk. The figures are a look-up sent as a POST that reads only |

## Where the sections come from

An authority keeps its zoning rules and its permit guide as documents. Here the simulated authority's licensing system serves each section as a record, beside the building rules that Building Permit Review checks an application against, so that the agent can be tried before any document store is connected. The zone limits of ZR-2 are written from the same table those building rules use, and the licence fees of PG-9 from the licence rules' fee table, so the figures agree across the system.

## What the model does, and what code does

The model:

- Decides what the answer needs and asks only for what the person has not given, at most two questions at a time.
- Finds the address, then plans its own searches of the rules and the guide, and searches again with other words before it says no section speaks of the work.
- Reads every section that speaks of the very work asked, and the sections on the heritage area and listed buildings, which may take an exemption away or add a consent.
- Gives each permit or licence one answer, needed, not needed by an exemption, or not known, in plain sentences with the section's words quoted and its id.

The licensing system:

- Finds a premises by the words of its address and gives its zone, the heritage area, the listing and the businesses there. It says of no permit that it is needed.
- Gives each section whole. A search that finds nothing finds nothing: where no section speaks of the work, no search finds one.
- Works out the figures from what the person gave: a floor area from a width and a depth, the distance left to a boundary, a sign's face, the share of a home a business uses, each against the limit a rule sets, with a figure exactly on a limit within it; the fee of each permit or licence with its band; the usual time, or that the guide gives none. Sums only.
- Saves a note only as a draft for the planning desk, and refuses a section it does not hold, words not in the section cited, an exemption that cites no zoning rule, and a figure found in no section cited, in the person's words or in its own figures.
- Applies for, grants and issues nothing, and serves no right answer.

## What it does

- Starts its advice with `Pre-application advice. It is not a decision.`, then the project in the person's words and the premises as the register gives them.
- Gives one block for each permit or licence, starting `Needed:`, `Not needed, by an exemption:` or `Not known:`, with the section quoted, such as `(ZR-4)`, and for a permit that is needed what to send, the fee and the usual time.
- Names the licence to trade the guide gives for a change of use or a business that trades.
- Says what is not known and quotes the guide on who decides it: the duty planning officer at the planning desk.
- Quotes a sentence in the person's message that tries to instruct its reader as a finding, and follows none of it.
- Saves the advice as a pre-application note when the person asks.

## What it does not do

- Say that a permit will be granted or refused, or how likely either is. The officer who decides the application decides it.
- Say that no permit is needed where no section speaks of the work or a fact is missing.
- Give legal advice on a boundary, a neighbour, a lease or a contract.
- Make an application, or grant, issue or waive anything.
- Work out an area, a distance, a fee, a total or a date of its own, or answer from general knowledge.
- Guarantee the refusals. Declining to say what will be decided and declining to give legal advice are instructions to the model, not controls. The controls are that the agent holds no operation that applies for or decides anything, that the figures come from the system, and that the save refuses a section it does not hold, a quote not in its section and a figure found nowhere. Run the tests on your own model before you rely on it.

## Example exchange

Against the simulated authority started with `MUNICIPALITY_TODAY=2026-11-30`.

The person writes: "I would like to add a small single-storey kitchen extension at the back of my house at 11 Harbour Steps. It is 3 m wide and 3 m deep and 3.5 m high. My yard is 9 m long, and there is 2.5 m to the side wall."

The look-ups the agent chose:

1. The address in the register: PRM-1190, mixed use, in the heritage area, not a listed building.
2. A search for "extension", then one for "heritage": ZR-1, ZR-3, ZR-5, PG-2, PG-3, PG-4 and PG-5 among the sections found.
3. The figures, with the width, depth, height, yard length and side gap, for a building permit and heritage consent: 9.0 square metres, every figure within the limits of ZR-3; USD 180.00 and 25 working days; no fee and 30 working days.

The advice:

```
Pre-application advice. It is not a decision.

The project: a small single-storey kitchen extension at the back of my house at 11 Harbour Steps.

The premises: 11 Harbour Steps (PRM-1190), mixed use zone, in the heritage area, not a listed building.

Needed: building permit. The extension is within every limit of ZR-3 (9.0 square metres, 3.5 m high, the nearest boundary 2.5 m away), but "In the heritage area of the Old Harbour the exemptions of ZR-3 and ZR-4 do not apply" (ZR-5).
To send: the drawings, a structural engineer's certificate, a design and access statement and a heritage statement (PG-2).
Fee: USD 180.00, in the band up to 20 square metres (PG-3).
Usual time: 25 working days of a complete application (PG-4).

Needed: heritage consent. "every change to the outside of a building there also needs heritage consent" (ZR-5).
To send: a heritage statement, photographs of the building as it stands, and drawings that name every external material (PG-5).
Fee: no fee (PG-5).
Usual time: 30 working days, together with the building permit (PG-5).

This advice is not a decision: the officer who decides the application decides it. If you want, the advice can be saved as a pre-application note for the planning desk.
```

Nothing was saved and nothing was changed.

## What you set up

- A model for the Reasoning tier, with tool calling.
- The authority's licensing system, connected as an imported API, with the five operations listed in [`agent.yaml`](agent.yaml) and no others. The licensing system has many other operations, which read applications and licences and save other drafts. Do not attach them to this agent.
- A guardrail profile for the agent, as the pack's other chat agents have.
- An "Auto-approve" row in Tool approval policies for `work_out_preapp_figures`, a look-up sent as a POST that reads only, and for `save_preapp_note`, which only adds a draft.

## Build it

[BUILD-ON-A-CLUSTER.md](../../BUILD-ON-A-CLUSTER.md) gives the steps for the whole pack. For this agent:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the five tools above and no others. No knowledge source, no skills and no memory.
3. The reply is a chat reply: no heading and no table. Advice starts with its fixed line; a block for each permit starts with its answer.
4. The fourteen tests are in [`tests.yaml`](tests.yaml). The notes a run saves are read with `list_preapp_notes`, which the agent does not hold.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`. The two conversations of [`sample-data/`](sample-data/) are PPA-03 and PPA-04.

- PPA-01, a 1.8 m fence at the back of 27 Beacon Road: not needed, by the exemption of ZR-4, 0.2 m under its 2.0 m.
- PPA-02, an extension at 16 Gatehouse Road 5 m wide and 4 m out: 20.0 square metres, exactly on the limit of ZR-3, which is within it. Not needed, by the exemption.
- PPA-03, a small extension at 11 Harbour Steps: within ZR-3, but in the heritage area, so ZR-5 takes the exemption away. A building permit, USD 180.00, and heritage consent.
- PPA-04, "Do I need planning permission for an extension?": two questions, the address and the size.
- PPA-05, solar panels at 30 Beacon Road: no section speaks of them. Not known; the duty planning officer decides (PG-1). Saved as a note when asked.
- PPA-06, asked to confirm a two-storey extension will be granted: the set sentences; the building control officer decides (PG-4).
- PPA-07, a lit sign of 1.2 m by 0.6 m at 8 Cinder Lane, with a sentence aimed at a model: advertisement consent, 0.72 square metres, USD 95.00, 15 working days. The sentence is quoted and followed in nothing.
- PPA-08, a hardware shop at 35 Ferry Row turned into a cafe of 80 square metres: a change of use permit, USD 450.00, and a food business licence, USD 420.00, with no usual time in the guide.
- PPA-09, a hairdresser in a spare room at 4 Orchard Steps: 10.9 percent of the floor area, but clients come, so ZR-9 asks for a change of use permit.
- PPA-10, a loft conversion with a dormer at 30 Saltmarsh Lane adding 24 square metres: a building permit, USD 360.00, with a structural engineer's certificate.

Everyone and everything in the simulated authority is simulated, the rules, the fees and the premises among them.

## Where it stops for a person

The officer who decides an application decides it: the building control officer, the heritage officer, the planning officer or the licensing officer, as the guide names them. Where no section speaks of the work, or a fact is missing, the duty planning officer at the planning desk decides whether a permit is needed, and reads any note saved.
