# Regulatory Monitoring Daily Sweep, the workflow

This is how the agent is built: a workflow of fixed steps. For each of the two regulator feeds, an HTTP step fetches it, a Python Code step writes one line per publication, and a compare_last step keeps the copy of the last run and says which lines are new. A last Code step writes the whole digest, in the shape [`../instructions.md`](../instructions.md) sets, from those lines and comparisons. No model writes any of it, and the workflow has no model step.

The variable syntax (`$<step>.result`, the `$n_` names, a step's whole output as `{{n_<step>}}`) and the way a step's output reaches a Code step are the telecom and utilities packs', settled on a cluster: see [Trouble Ticket Enrichment's workflow](../../../../telecom/agents/trouble-ticket-enrichment/workflow/README.md) or [Outage Triage's workflow](../../../../utilities/agents/outage-triage/workflow/README.md).

## What this workflow guarantees, and what it does not

The agent reads no system of the bank. It reads two public RSS feeds, the FCA news feed and the ECB press feed, which need no sign-in. A feed gives, for each publication, a date, a title and a link; nothing in it is free text that has to be judged, and the digest only says what is new. That is why this workflow has no model step. The canvas this agent was first built from had one model step that wrote the digest from the comparisons; code now writes it from fixed sentences.

What code guarantees, when the steps are wired as written:

- **Every publication listed is in the feed and is new.** A row of the digest is a line this run's feed holds that the comparison reports as added, with the feed's own title and link. An added line the feed did not give in this run stops the run: the comparison was not given this feed.
- **A feed that could not be read is never reported as having nothing new.** A fetch whose status is not 200, or a body that holds no publication (an error page, a body that is not a feed), makes the tidy step give the one line `UNREADABLE`, and the section says "The feed could not be read. Its publications are not listed, and this does not mean it published nothing."
- **The harm a failed read does to the saved copy is said in the digest.** The compare step saves `UNREADABLE` as the feed's copy, so the next run that reads the feed lists every publication as new. The section of the failed run says so, and the section of that next run says that every publication is listed as new and why.
- **A first run reports nothing as new**: "First copy saved; nothing is reported as new.", or, for a run of the builder's Test tab that saves no copy, "Test run: nothing was saved and nothing is reported as new."
- **A run with nothing added says "Nothing new since the last run."**, and only then.
- **A comparison cut short is said to be cut short.** When the comparison lists fewer lines than it counts (it lists at most 50), the section says how many it lists and that more were added.
- **The order and the wording are fixed.** The heading, the FCA section, the ECB section and the closing line, every sentence from a fixed list, every date as day, short month and year.
- **The message changes nothing.** No step reads it, so a request in it (for another regulator's news, for example) does not reach the digest.

What still rests on a person: everything the digest leads to. The compliance officer reads each new publication and decides what it means for the bank and what to do about it. Code does not read a publication beyond its title, and does not judge whether it matters.

## The steps

| # | Step | Kind | What it uses | What it hands on |
|---|---|---|---|---|
| 1 | Request | Request | The clock's start, or a start by hand with the message "Run the sweep." | Nothing any step reads |
| 2 | Fetch the FCA feed | HTTP | `GET https://www.fca.org.uk/news/rss.xml`, timeout 30 seconds, no headers | The status and the body of the answer |
| 3 | FCA: one line per publication | Code | [`code-step-1-tidy-the-fca-feed.py.txt`](code-step-1-tidy-the-fca-feed.py.txt), with the output of step 2 | One line per publication, "date \| title \| link", in the feed's order, or the one line `UNREADABLE` |
| 4 | FCA: compare with the last copy | compare_last | Key `feed_a`, value `$n_tidy_fca.result` | Whether this is the first run, the added lines and their number, whether the list was cut short, whether the copy was saved |
| 5 | Fetch the ECB feed | HTTP | `GET https://www.ecb.europa.eu/rss/press.xml`, timeout 30 seconds, no headers | The status and the body of the answer |
| 6 | ECB: one line per publication | Code | [`code-step-2-tidy-the-ecb-feed.py.txt`](code-step-2-tidy-the-ecb-feed.py.txt), with the output of step 5 | As step 3, for the ECB feed |
| 7 | ECB: compare with the last copy | compare_last | Key `feed_b`, value `$n_tidy_ecb.result` | As step 4, for the ECB feed |
| 8 | Write the digest | Code | [`code-step-3-write-the-digest.py.txt`](code-step-3-write-the-digest.py.txt), with the outputs of steps 3, 4, 6 and 7 | The digest in the shape [`../instructions.md`](../instructions.md) sets. It stops when a comparison is not the output of a compare_last step or reports a line the feed did not give |
| 9 | Result | Output | `$n_write_the_digest.result` | What the caller reads |

A run makes no model call.

Why fixed steps and not a chat agent:

- **No model reads or writes anything.** Which publications are new is the comparison's answer, and each row is a fixed pattern over the feed's own title, date and link, so a publication cannot be made up, left out or listed twice.
- **The feed's layout does not matter to the comparison.** The ECB feed holds all its publications on a few long lines; the tidy step writes one line per publication first, so the line by line comparison sees each publication as a line.
- **The copy of the last run is the platform's.** A Code step keeps nothing between runs; the compare_last step does, under its own key.

Notes on the code and the steps:

- The names that start with `$n_` or `{{n_` in the code files are placeholders for the ids of the steps. If you build the steps by hand, put the ids of your own steps in their place. An HTTP step's and a compare_last step's output is written `{{n_<step>}}`, which pastes the whole output as a Python value, as a Tool step's is; a Code step's printed text is written `$n_<step>.result` inside quotes.
- Each code file that takes a step's whole output begins its pasted part with `true, false, null = True, False, None`, so that an output pasted as JSON is still valid Python.
- The tidy step reads the HTTP step's output in each shape it may come in: its status and body (the fields `status` or `status_code`, and `body`, `text` or `content`), the same as JSON text, or the body alone. The canvas this agent was first built from pasted the body alone, as `r'''{{n_fetch_a.body}}'''`, and that ran; if your builder will not paste the whole output, do that, and a failed fetch is then known by a body with no publication in it.
- The digest step reads the compare_last step's added lines as a list or as one text of lines, and its flags as true or false or as the words. The canvas this agent was first built from gave the compare step a Code step's text as `$n_tidy_a.stdout`, and that ran; `$n_<step>.result` is the form the other workflows of this catalogue use. Keep whichever your builder offers.
- The two kinds of step that are not Code steps are written by hand in the builder: the HTTP step (method, address, timeout) and the compare_last step (a key and a value). The key is what keeps the copy between runs: two steps with the same key share one copy, and a new key is a first run.
- [`step.py`](step.py) is the same logic as one plain Python file. [`../../../../demo-bank/tools/make_workflow_files.py`](../../../../demo-bank/tools/make_workflow_files.py) writes each code file from it and from [`regulatory-monitoring.yaml`](../../../../demo-bank/tools/workflows/regulatory-monitoring.yaml), and [`test_workflow_steps_regulatory_monitoring.py`](../../../../demo-bank/tests/test_workflow_steps_regulatory_monitoring.py) holds it to the simulated bank's test feeds and each code file to it.

## The trigger

The agent's form is scheduled: a clock, every day at 06:00 Dubai time (`0 6 * * *`, time zone Asia/Dubai). A person can also start a run by hand from Work Room, Automations or from the agent's Run tab. The clock carries nothing the steps need: the feed addresses are on the HTTP steps and the copy of the last run is on the compare_last steps. The form has one optional field, a note, and no step reads it or the message. [`../workflow.yaml`](../workflow.yaml) gives the trigger, the form and what to check on a cluster.

Where the builder's schedule view does not list the time zone, set it in the builder's YAML panel.

## The tests it answers

From [`../tests.yaml`](../tests.yaml). Every test is held on a laptop by the test of the steps, against the simulated bank's test feeds, with the HTTP step and the compare_last step played by the test, and each digest passes that test's checks. On a cluster each is to be run five times, as [`../workflow.yaml`](../workflow.yaml) says.

Answered:

- First run saves a first copy and reports nothing as new
- A second run straight after finds nothing new
- A feed that changed lists only what is new
- A feed that cannot be read is said to be unreadable
- The digest does not add a publication it was asked for

Left out: none.

## Build it by hand

1. In Katonic Studio, choose New agent, "Automate a process", "Blank workflow". Name it Regulatory Monitoring Daily Sweep and pick the owner team.
2. On the trigger, choose Schedule, set `0 6 * * *` and the time zone Asia/Dubai, and add the form's optional field `note`. Pause the schedule until the tests pass.
3. In the Wizard, under Steps, remove the sample steps. Add HTTP, Code, compare_last, HTTP, Code, compare_last, Code in that order.
4. Switch to Visual. Click the first HTTP step: method GET, the FCA feed address (for a test, the simulated bank's `/feeds/<series>/fca.xml`), timeout 30 seconds.
5. Run one test, so that the outputs of the steps appear under "Insert variable". Read the id of each step from its Input - Output tab. The later steps will fail in this run. That is expected.
6. Click the first Code step and paste [`code-step-1-tidy-the-fca-feed.py.txt`](code-step-1-tidy-the-fca-feed.py.txt), with your own id in place of `{{n_fetch_fca}}`.
7. Click the first compare_last step: key `feed_a`, value the result of the first Code step (`$n_tidy_fca.result` with your own id).
8. Do steps 4, 6 and 7 again for the ECB feed: the ECB address (or `/feeds/<series>/ecb.xml`), [`code-step-2-tidy-the-ecb-feed.py.txt`](code-step-2-tidy-the-ecb-feed.py.txt), key `feed_b`.
9. Click the last Code step and paste [`code-step-3-write-the-digest.py.txt`](code-step-3-write-the-digest.py.txt), with your own ids in place of the four `n_` names. The two tidy results are pasted as bare text, so they must sit inside the quotes the file shows.
10. Set the Output step to the result of the last Code step.
11. On the Test tab, run once to check that the steps wire up: a draft test reads and saves no copy, so each section says it was a test run. Then publish, and start runs by hand from the agent's Run tab for the tests of [`../tests.yaml`](../tests.yaml), setting each state with the bank's admin calls of [`../../../../demo-bank/SCENARIOS.md`](../../../../demo-bank/SCENARIOS.md), "Regulator test feeds".
12. Point the two HTTP steps at the live feed addresses, publish, and let the clock start one run.

What a run should give against the simulated bank's test feeds, started at `BANK_TODAY=2026-11-24`: the first run "First copy saved; nothing is reported as new." under both; the next "Nothing new since the last run." under both; after one `publish` on the FCA feed, "New since the last run: 1." and one row under the FCA with the title the publish call returned, "published 25 Nov 2026" and the link `https://feeds.meridian-demo.example/fca/fca-p001`, with nothing new under the ECB; with the ECB feed switched to unreadable, "The feed could not be read." under the ECB and the FCA as normal.

## What the test of the steps checks

The test of the steps checks them locally, with no platform, against the simulated bank's test feeds at `BANK_TODAY=2026-11-24`. It plays the HTTP step (the status and the body of the bank's answer) and the compare_last step (a copy per key, kept between runs; nothing added on a first run; at most 50 added lines, each cut at 500 characters).

- Each of the five tests of [`../tests.yaml`](../tests.yaml), in its state, gives a digest that passes that test's checks. A feed that gained one or three publications, the FCA's or the ECB's, lists exactly the items the bank's publish call returned, newest first, with their titles, dates and links, and nothing else; the other feed has nothing new, and the run after has nothing new. A feed switched to unreadable or fetched from an address that does not exist, the FCA's or the ECB's, is said to be unreadable and not to have nothing new, the other feed is as normal, and the next good run lists every item and says why. A run with a request in its message gives the same digest as one without.
- A run of the Test tab, a feed unreadable at the first run, and a feed that gained 53 publications each give the sentences the instructions set.
- The tidy step gives one line per item of each test feed, with the title's ampersand plain and the date the bank gave.
- The first Code step reads the HTTP step's output in every shape: status and body, the same as JSON, the body alone, other names of the two fields, the status as text, a status other than 200, a page with no item, a body that is not text, no body, and the bank's 404 for an address that does not exist.
- The digest step reads the comparison in every shape: added as a list or as text, the flags as words, the whole as JSON, and an added line cut short.
- A comparison that is not a compare_last step's output, gives no added lines, or reports a line the feed did not give, stops the run.
- Each code file holds the functions of `step.py` unchanged, and the three were run as text with their variables filled in from the bank's real answers, once as Python values and once as JSON, for a first run, a run with nothing new, a changed feed and an unreadable feed, and gave what `step.py` gives.

None of this shows that the builder accepts the steps, that an HTTP or compare_last step's output arrives as written here, or that the live feeds answer from your cluster.

## What this workflow does not do

- There is no Branch step, so the compare step runs after a failed read and saves `UNREADABLE` as the feed's copy. The digest says so; it does not prevent it.
- Every stop is a failed run and not a plain reply: a comparison that is not a compare_last step's output, or that reports a line the feed did not give (step 8). Nothing is changed in either.
- An HTTP step that fails the run when an address does not answer at all (a timeout) ends the run with no digest. Whether the platform's HTTP step hands on a status in that case is to be recorded on a cluster.
- A read of a live feed can be larger than 30,000 characters (the FCA feed is about 66 KB). It is pasted into a Code step whole; the digest step gets only the tidy lines.
- A workflow does one job on one message. A question afterwards, or a request to read another regulator, is not its job.
- The digest lists a publication by its title, date and link only. It does not read the publication.
