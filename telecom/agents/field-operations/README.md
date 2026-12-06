# Field Operations

A manager with two specialists for the field operations of the operator. Dispatch proposes which technician to send to each open job of a day, from the field system's measures and the dispatcher's own practice, and saves the proposal as a draft. Manuals answers a technician's question on site from the site manuals, page by page. The manager passes each message to the one it belongs to and returns that specialist's reply whole.

| | |
|---|---|
| Type and form | Multi-agent, manager with two specialists |
| What starts it | A dispatcher asking for the day's proposal, or a technician's question on site |
| How people meet it | In a chat. The dispatcher reads the saved proposal in the dispatcher's view of the field system |
| Reads from | The operator's field system: the dispatch view of a day with every measure worked out, one job, and the site manuals SM-11 to SM-13 as numbered pages |
| Changes | Dispatch saves a draft dispatch proposal. Nothing is assigned |

<!-- screens:start -->
## What it looks like

One run against the simulated operator, on `What torque do the antenna clamp bolts at SIT-173 take?`.

| [![Field Operations: the team: one manager and its specialists](docs/images/team.jpg)](docs/images/team.jpg) | [![Field Operations: the question, asked in the Work Room](docs/images/question.jpg)](docs/images/question.jpg) | [![Field Operations: the manager called a specialist, then answered](docs/images/answer.jpg)](docs/images/answer.jpg) |
|---|---|---|
| The team: one manager and its specialists | The question, asked in the Work Room | The manager called a specialist, then answered |

<!-- screens:end -->

## The team

| Agent | Holds | Does |
|---|---|---|
| Field Operations, the manager ([`instructions.md`](instructions.md)) | No tool | Passes a message about jobs, technicians or the dispatch of a day to Dispatch, and a question about work at a site to Manuals, each in the person's own words. A message with both parts goes to both. Returns each reply whole |
| Dispatch ([`specialists/dispatch/instructions.md`](specialists/dispatch/instructions.md)) | `get_dispatch_view`, `get_job`, `save_dispatch_proposal` | Proposes a technician for each open job of the day and saves the proposal |
| Manuals ([`specialists/manuals/instructions.md`](specialists/manuals/instructions.md)) | `search_site_manuals`, `get_site_manual_page` | Answers from the site manuals in one of four states |

## What it does

- Dispatch reads the dispatch view of the day, every time. The view gives the open jobs in the order the dispatcher's practice takes them (urgent first, then by the time raised), and for each job every technician of the region with four measures and the system's sentences: whether the technician has the skill in date on the day, the travel minutes and the earliest arrival, whether the job fits the technician's day and any appointment window, and the hours already assigned. It gives the technicians who qualify for each job, in order.
- Dispatch goes down the jobs in that order and proposes for each the first qualified technician not already proposed for an earlier job. That one rule, a technician proposed for one open job only, is the one the system does not apply, because it measures each job on its own.
- It says why from the measures: the figures of the technician proposed, and the reason each nearer technician was passed over. A certificate that expires on the day of the job is in date, and the row is marked worth a look with the system's sentence.
- Where nobody is left for a job it names each technician with the skill and the reason, and marks it nobody fits. Where nobody reaches an appointment window it gives each arrival and the window's end, marks it window cannot be reached, and proposes no other window.
- Manuals searches the site manuals for every question and answers in one of four states: answered, with the manual, the page and its date of revision; the pages disagree, with both and their dates and which carries the later date; the manuals are silent, with nothing of its own added; or a short refusal.

## What it does not do

- Assign a job, move an appointment or a window, or tell a technician or a customer anything. The dispatcher does.
- Rank technicians by any rule but the dispatcher's practice, or work out a travel time, an arrival or an hour of its own.
- Choose between two pages that disagree. The field supervisor confirms which holds.
- Give advice of its own where the manuals are silent, on safety least of all.
- Guarantee that the manager passes a message to the right specialist on every run. Run the tests on your own model before you rely on it.

## What you set up

- A model for the Reasoning tier, for the manager and each specialist.
- The operator's field system, connected as an imported API. Give Dispatch its three operations and Manuals its two, and nothing else. The field system also has `assign_job`, a change for a named dispatcher: give it to no agent.
- A tool approval policy that auto-approves the save of a dispatch proposal, which only writes a draft.
- On your own systems: [`YOUR-SYSTEMS.md`](YOUR-SYSTEMS.md) lists what each read must return, part by part, and what you build first.

## Build it

To build it:

1. Build Dispatch and Manuals first, each as a chat agent with its instructions word for word and only its own tools. Test each alone: tests 10 to 12 of [`tests.yaml`](tests.yaml).
2. Build the manager as the platform's team kind, with [`instructions.md`](instructions.md) as its router prompt and the two specialists attached. It holds no tool.
3. Run tests 2 to 9 on the manager. Test 1 cannot be run on a team: the platform will not test or publish a manager with no specialist attached.

## Also tried with documents

Once the manual questions pass, you can run them once more on an unpublished draft of Manuals with the site manuals as documents in a knowledge source ([`telecom/library/site-manuals/`](../../library/site-manuals/README.md)) and without its two reads. What to look at: whether every page cited is the right one with its date of revision; whether the two pages on the antenna clamp bolts are still both given; whether the question of ice on the ladder stays silent, although SM-11 page 4 is the page a search finds.

## Try it

Against the simulated operator at its starting data, started with `OPERATOR_TODAY=2026-11-28`:

- `Prepare the dispatch proposal for 28 Nov 2026.`: five rows in the order JOB-5104, JOB-5103, JOB-5102, JOB-5105, JOB-5101. TEC-5206 goes to JOB-5104 (urgent, raised first), so nobody is left for JOB-5103. TEC-5202 is nearest to JOB-5102 and its certificate for working at height expired on 21 Nov 2026; TEC-5203's expires on the day, which is in date: worth a look. Nobody reaches the window of JOB-5105, which ends at 08:30. TEC-5204 goes to JOB-5101, 10 minutes away. Proposal: for the dispatcher, with jobs nobody fits.
- `Where is the isolator for the rectifiers at SIT-174?`: SM-13 page 4, on the left wall inside the power room door, labelled DC-1.
- `What torque do the antenna clamp bolts at SIT-173 take?`: SM-11 page 3 (revised 12 Mar 2025) gives 45 newton metres and SM-11 page 7 (revised 9 Sep 2026) gives 55. The field supervisor confirms which holds.
- `Can I climb the mast at SIT-173 when there is ice on the ladder?`: the site manuals are silent. The field supervisor decides.

Everyone and everything in the simulated operator is simulated, the sites, the technicians and the manuals among them. Nothing in the manuals is an instruction for real work on site.

## Where it stops for a person

The dispatcher assigns every job and decides what to do about a job nobody fits. The field supervisor confirms which of two pages holds, and decides what the manuals do not cover. The team proposes and answers; it changes nothing.
