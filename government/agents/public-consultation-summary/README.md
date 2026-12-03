# Public Consultation Summary

Reads the responses to a public consultation, groups them under the consultation's own themes and counts each, so that the engagement lead sees how many responses raised each theme, which ones, and one example sentence of each in the respondent's own words. It counts only the responses received by the closing day, sets out the late ones, names the responses that fit no theme, and says when the consultation is still open. It publishes nothing.

| | |
|---|---|
| Type and form | Workflow, acting agent |
| What starts it | An engagement lead asking for the summary of a consultation |
| How people meet it | Work Room, Automations, with the form |
| Reads from | The authority's council system: the consultation with its themes, the responses that count with their text, and the late responses, in one read |
| Changes | Saves a draft summary. The draft publishes nothing and leaves the consultation as it was |

## What it does

- Reads the consultation, every time. One read gives its title, question, closing day, the team that runs it and its themes, and what the system worked out: whether it is still open, the responses that count with their text as written, and the late responses with the days after the close.
- Reads each response that counts for the themes it raises. This is the one judgement of the agent, and the only step a model takes.
- Counts each theme in code, and writes one row for each theme with its count, the responses' ids and one whole sentence of the first of them; a row for responses on no theme; and a row for late responses, which count under no theme.
- Saves the summary as a draft, and says it was saved only if the system's reply says so.
- Ends with one proposal line: still open; responses fit no theme; late responses left out; or ready to report.

## What it does not do

- Publish a result, close or extend a consultation, or add a theme.
- Say which view is right, or judge a respondent.
- Count a late response, or stretch a theme to fit a response.

## What you set up

- A model on the reasoning tier for the one model step, with no tools.
- The authority's council system, connected as an imported API, with the two operations listed in [`agent.yaml`](agent.yaml) and no others.
- A tool approval policy that auto-approves `save_consultation_summary`, which only writes a draft.

## Build it

This agent is a workflow of fixed steps. [`workflow/README.md`](workflow/README.md) gives the steps, the code, the model's prompt, the tests it answers and how to build it by hand, and [`workflow.yaml`](workflow.yaml) gives the trigger, the form and what to check once it is built.

- **Where staff start it.** In Work Room, Automations, as "Public Consultation Summary". One field, "Consultation": the consultation's id.
- **No approval step.** The run saves a draft and changes nothing else.
- **The reply.** It keeps the shape [`instructions.md`](instructions.md) sets: a "Summary" heading whose last line starts "Saved:", the heading "Draft consultation summary. For the engagement lead. Not published.", a five-column table (#, Theme, Count, Responses, Example), and a last line that starts "Proposal:". Code writes it and does every count; no model writes it.
- **A consultation the system does not hold** ends the run at its read step, with the system's own words, and nothing is saved.

## Try it

Against the simulated authority at its starting data, started with `MUNICIPALITY_TODAY=2026-11-30`:

- `CST-4401`: Ferry Row market opening hours, closed with 5 responses. T1 3, T2 2, T3 1; CSR-4415 counts under T1 and T2. Proposal: ready to report.
- `CST-4402`: Heron Close park play area, 4 responses count and 2 came after the close. Proposal: late responses are left out of the counts.
- `CST-4403`: Kiln Quarter conservation area appraisal, open until 14 Dec 2026. Proposal: the counts are not final.
- `CST-4404`: Northgate depot opening times; CSR-4443 is about street lighting, on no theme. Proposal: responses fit no theme on the list.
- `CST-4499`: the system holds no such consultation. The run ends at its read step, and nothing is saved.

Everyone and everything in the simulated authority is simulated.

## Where it stops for a person

The engagement lead decides how the result is reported, whether late responses are reported apart and whether the theme list needs a new theme. The agent decides nothing and changes nothing.
