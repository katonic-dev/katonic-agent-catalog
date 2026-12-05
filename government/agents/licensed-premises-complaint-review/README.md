# Licensed Premises Complaint Review

Reads a premises licence for the sale of alcohol and recorded music, with its numbered conditions and the residents' complaints about the premises, and sets each complaint beside the condition it bears on, quoting the complaint's own sentence, so that the licensing officer reads one file before deciding whether any step is taken. A complaint that bears on no condition is set apart, and a complaint with no text held is named. It never finds a breach, starts a review or changes the licence.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | The licensing officer asking for the complaints about a licensed premises to be reviewed |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's licensing system: the licence with its hours and conditions, and each complaint with the day it was received and the resident's text, in one read |
| Changes | Saves a draft of the review. The draft finds no breach and leaves the licence as it was |

## What it does

- Reads the licence, every time. One read gives the premises by name, id and address, the hours, the conditions in order with the words the licensing team files a complaint under each by, and each complaint with the day it was received and the resident's text, or that none is held.
- Reads each complaint for the condition it bears on and the sentence that does. This is the one judgement of the agent, and the only step a model takes.
- Holds that reading to the licence in code: every complaint with text answered, a condition on the licence or none, a quote word for word in the complaint that holds a word the condition is filed under, a complaint and a condition given together once, no complaint set apart that holds a condition's words, and a complaint that holds the words of two conditions set beside both.
- Writes the licence, one row for each condition with the complaints beside it, each quoted as its whole sentence, the complaints set apart, and each complaint with no text held.
- Follows no instruction written in a complaint.
- Saves the review as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: complaints with no text held; complaints beside the conditions; or every complaint set apart.

## What it does not do

- Find a breach, start a review of the licence, or add or change a condition.
- Write to the premises or to a resident.
- Say whether the premises broke a condition or whether a resident is right.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's licensing system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_complaint_review`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Licensed Premises Complaint Review". One field, "Premises licence": the licence's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft complaint review. For the licensing officer. No breach is found and the licence is unchanged.", a five-column table (#, Part, What the records show, Source, Standing), and a last line that starts "Proposal:". Code writes it and quotes every complaint from its own text; no model writes it.
- **A licence the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `PLN-5901`: The Tannery Tap, four conditions and three complaints, each bearing on one of conditions 1, 3 and 4. Proposal: complaints bear on the conditions.
- `PLN-5902`: Gatehouse Social Club, three complaints about vans, prices and a member of staff, none bearing on a condition. Proposal: the complaints are set apart.
- `PLN-5903`: Heron Close Wine Bar, one complaint bearing on the closing condition and one taken with no text held. Proposal: complaints have no text held.
- `PLN-5904`: Cooper's Row Music Bar, one complaint whose one sentence bears on both the music and the closing conditions, and one on drinks outside. Proposal: complaints bear on the conditions.
- `PLN-5999`: the system holds no such licence. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The licensing officer reads each complaint beside its condition, gets the text of any complaint taken with none, and decides whether any step is taken. The agent decides nothing and changes nothing.
