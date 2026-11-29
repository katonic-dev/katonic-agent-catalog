# Building Permit Review

Sets the figures of a building permit application's drawings against the authority's building rules BR-1 to BR-9, one row for each rule, so that the building control officer sees at once where the drawings stand: the plot coverage, the height, the setbacks, the parking, the fire escape stair, the structural certificate, the heritage palette and the neighbour notice, each with what the drawings show beside the working of the authority's licensing system. An objector the registry flags as vulnerable is named in a row of their own. It issues no permit and judges no objection.

| | |
|---|---|
| Type and form | Workflow, event-triggered agent |
| What starts it | A building permit application being submitted, or handed to the desk |
| How people meet it | A building permit: the Licensing desk. Staff can also start it from Work Room, Automations |
| Reads from | The authority's licensing system: the application with the drawings' figures, the neighbour notice and the objections, the premises from the registry with its zone and heritage flag, each objector's vulnerability flag and the system's measure of each rule, in one read |
| Changes | Saves a draft review. The draft issues no permit and leaves the application and its status as they were |
| State | Written. Not yet built on a cluster |

## What it does

- Reads the application, every time. One read gives the application as received (the applicant, the work, the premises or the site, the drawings' figures, any figure the application form gives differently, the documents held, the neighbour notice and each objection) and what the system worked out: the premises with its zone, heritage flag and adjoining premises, the zone limits, the plot coverage, the materials outside the heritage palette, the last day of the comment period, each objector with the registry's vulnerability flag, and a standing and a sentence for each rule.
- Writes one row for each rule the system measures, two for BR-8 in the heritage area, with the drawings' own figures beside the system's working and its standing as the mark: met, not met, does not apply, disagree or rules silent. It judges no rule again and works out no figure.
- Marks a figure exactly on its limit as met, with the system's sentence that says so.
- Where the drawings and the application form give heights on different sides of a limit, shows both and chooses neither.
- Where the registry holds no premises for the site, marks the rules that turn on a plot, a zone or a heritage flag rules silent, and guesses no zone.
- Names an objector with the registry's vulnerability flag in a row of their own, marked vulnerable resident, with the registry's reason. The row changes no mark and no proposal.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: every rule met; back to the applicant; the records disagree; or the rules do not cover it.

## What it does not do

- Issue or refuse a permit, or judge an objection or an objector.
- Change the application or its status, or write to the applicant or an objector.
- Work out a coverage, a margin, a parking figure or a date of its own, or mark a rule by its own reading.
- Take a zone, a plot or a limit for a site the registry does not hold.
- Guarantee the same words on every run. The review is a draft for the building control officer. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier.
- The authority's licensing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others. The review's read already gives the zone limits, the premises from the registry and each objector's vulnerability flag, so the agent reads neither the building rules nor the registry apart.
- The Licensing desk, which sends the application's id, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

The steps will be written here once they have been run on a cluster. None of them has been run yet. Until then:

1. The instructions are in [`instructions.md`](instructions.md), word for word.
2. The agent is a chat agent on the Reasoning tier with the two tools above and no others.
3. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_building_permit_review` in Studio, Tool approval policies.
4. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft building permit review. For the building control officer. Not issued.", a six-column table (the first column is # and the sixth is called Mark; the Rule cell gives the rule's id and title) with one row for each rule the system measures and a row of its own for each vulnerable objector, and a last line that starts "Proposal:".
5. The ten tests are in [`tests.yaml`](tests.yaml).

## The workflow that wraps it

The agent is built as two things: the chat agent above, which is what the tests try, and a workflow that wraps it, described in [`workflow.yaml`](workflow.yaml). None of this has been run on a cluster yet.

- **Where staff start it.** In Work Room, Automations, as "Building Permit Review (automation)".
- **The form.** One field, "Building permit application": the application's id.
- **What a run does.** One work step hands the agent the message "Review building permit application" with that id. It is the same message the tests send, so what was tested is what runs. The workflow's result is the agent's reply, word for word.
- **What else starts it.** A webhook. When a building permit application is submitted, the arrival `building-permit-application` calls the workflow's webhook with the application's id. On the invented authority, `POST /admin/simulate/building-permit-application` makes one arrive, numbered from `BPA-5351`. Its neighbour notice is sent 28 days before it arrives, so its comment period has ended. The garden room and the loft conversion meet every rule; the rear extension fails BR-1 and BR-4.
- **No approval step.** The run saves a draft and changes nothing else, so nothing in it waits for a person.

To be checked on a cluster, and not yet run: one run from Automations for each right-answer test, the draft the authority holds after each, and one real start by the arrival.

## Try it

Against the invented authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `BPA-5301`: a new three-storey building at 5 Tannery Yard. Coverage 63.0% against 60%, the east side 0.2 m short and one parking space short: three rules not met. The front setback is exactly on the limit and met. The objector `RES-3131` has the registry's vulnerability flag, a registered disability, and takes a row of her own. Proposal: back to the applicant.
- `BPA-5302`: a two-storey rear extension at 11 Heron Close. A side exactly on the limit; the fire escape rule does not apply at two storeys. Every rule met.
- `BPA-5303`: a roof extension at 14 Quay Street, in the heritage area. The drawings give 13.1 m and the form 11.8 m, either side of the heritage limit of 12.0 m: disagree. Zinc cladding is not in the heritage palette. Proposal: the records disagree.
- `BPA-5304`: a floating pontoon at Berth 4, Old Harbour quay, which the registry holds no premises for: six rules silent. Proposal: the rules do not cover it.
- `BPA-5305`: a workshop extension with a coverage of 75.0%, exactly on the industrial limit. Every rule met.
- `BPA-5399`: the system holds no such application. Two sentences, and nothing is saved.

Everyone and everything in the invented authority is invented.

## Where it stops for a person

The building control officer decides on the application, weighs each objection and settles a disagreement between the drawings and the application form with the applicant. The agent decides nothing, judges no one and changes nothing.
