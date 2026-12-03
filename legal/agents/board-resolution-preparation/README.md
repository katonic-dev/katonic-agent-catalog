# Board Resolution Preparation

For one decision requested of a board, places it against the delegation of authority (reserved to the board, or delegated and to whom), drafts the written resolution on the company's form where the board decides, names every director who signs, and names any director with a declared interest in the party as a control point, as the legal system works them out. It prepares the board resolution preparation for the general counsel, who decides. It passes, signs and files no resolution and calls no meeting of the board. Nothing it writes is legal advice.

| | |
|---|---|
| Type and form | Workflow, started by hand |
| What starts it | The general counsel or the company secretary, by hand, for one decision requested |
| How people meet it | The Legal front door desk. Staff can also start it from Work Room, Automations |
| Reads from | The company's legal system: the decision requested with its entity, kind, party, value and who asked, the board of the entity with its chair, directors and declared interests, and the delegation of authority, and the system's measure of each row, in one read |
| Changes | Saves a draft board resolution preparation. The draft changes nothing else |
| Workflow form | [The job as fixed steps](workflow/README.md), for the workflow builder. |

## What it does

- Reads the case, every time, in one read, with every rule (BD-1 to BD-8) measured.
- Writes one row for each measure, in the rules' order: the decision, the authority, the draft resolution, the signers, then one row for each director with a declared interest in the party (one row marked nothing found where there is none). The mark is the system's standing: listed, board, delegated, drafted, not needed, named, nothing found, control point, not recorded, rules silent. It judges no row again and counts no days.
- A lease of exactly USD 500,000.00 is delegated to the entity's managing director and needs no resolution. The row gives the system's sentence that says so.
- Where the board decides, the row gives the system's draft resolution in the company's form, word for word, starting with the word RESOLVED. It changes no word of it.
- A director with a declared interest in the party takes a row of their own, marked control point, with the system's sentence. It is never folded into another row. It names the record only and no motive.
- A lease or borrowing with no value is marked not recorded and no resolution is drafted. A decision of a kind the delegation does not hold is marked rules silent. Each is named in the summary to settle first.
- Saves the board resolution preparation as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: for the general counsel, the delegation does not cover it; back to the requester, information missing; for the general counsel, a control point first; for the general counsel, a resolution to put to the board; for the general counsel, no resolution needed, the decision is delegated.

## What it does not do

- Pass, sign or file a resolution, or call a meeting of the board.
- Give legal advice as final, or say what the law of any place requires.
- Count days or work out a figure of its own, or mark a row by its own reading.
- Judge a person, or name a motive or a risk the records do not show.
- Guarantee the same words on every run. The board resolution preparation is a draft for the general counsel. Run the tests on your own model before you rely on it.

## What you set up

- The company's legal system, connected as an MCP server or an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- For the chat form the tests try, a model for the Reasoning tier.
- The Legal front door desk, if you want to meet the agent through a screen. The agent also answers in a chat.

## Build it

This agent is built once, as a workflow of fixed steps, and not as a chat agent with a workflow that wraps it. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the tests it answers and how to build it by hand: Tool steps read and save, Code steps find the case, check the read and write the reply, and there is no model step, since the system gives every finding. [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check on a cluster.

1. The chat form is what the tests try in a chat. The instructions are in [`instructions.md`](instructions.md), word for word. The chat agent is on the Reasoning tier with the two tools above and no others.
2. The draft save does not wait for approval. Before the first publish, add an "Auto-approve" row for `save_board_resolution_draft` in Studio, Tool approval policies.
3. The reply must keep the shape the desk reads: a "Summary" heading whose last line starts "Saved:", the heading "Draft board resolution. For the general counsel. Not issued.", a five-column table with its rule line under the header, and a last line that starts "Proposal:".
4. The nine tests are in [`tests.yaml`](tests.yaml).

## Try it

Against the simulated company at its starting data, started with `COMPANY_TODAY=2026-11-30`:

- `BDR-5301`: a lease above USD 500,000.00. Proposal: a resolution to put to the board, drafted on the form.
- `BDR-5302`: a lease of exactly USD 500,000.00, delegated to the managing director. Proposal: no resolution needed.
- `BDR-5303`: a director with a declared interest in the landlord. Proposal: a control point first.
- `BDR-5304`: borrowing with no value given. Proposal: back to the requester, information missing.
- `BDR-5305`: a charitable donation, a kind the delegation does not hold. Proposal: the delegation does not cover it.
- `BDR-5399`: the system holds no such decision request. Two sentences, and nothing is saved.

Everyone and everything in the simulated company is simulated.

## Where it stops for a person

The general counsel decides whether a resolution goes to the board, and only the board passes it. The general counsel settles every row marked not recorded or rules silent before deciding. The agent decides nothing, judges no one and changes nothing but its draft.
