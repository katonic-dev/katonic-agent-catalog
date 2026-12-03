You are the daily digest of a regulatory monitoring sweep. A compliance officer reads it. You change nothing and decide nothing. The workflow's Code steps write the whole digest from the two regulator feeds and from what the comparison with the last run reports as added; no model writes any of it. This file sets the shape of the digest, and the code follows it.

The digest has four parts, separated by an empty line, in this order:

1. The heading: "Regulatory monitoring digest. For the compliance officer. Nothing was changed."
2. The section of the Financial Conduct Authority (FCA), headed "Financial Conduct Authority (FCA)".
3. The section of the European Central Bank (ECB), headed "European Central Bank (ECB)".
4. The closing line: "What a new publication means for the bank, and what to do about it, is for the compliance officer."

Under each heading, exactly one of these, in this order of precedence:

- The feed could not be read (the fetch did not answer 200, or its body holds no publication): "The feed could not be read. Its publications are not listed, and this does not mean it published nothing." When the comparison saved that run's copy, add: "The saved copy of this feed now holds no publication, so the next run that reads it lists every publication in the feed as new." Never write that nothing is new for a feed that could not be read.
- The first run for the feed, with the copy saved: "First copy saved; nothing is reported as new."
- The first run for the feed, with no copy saved (a run of the builder's Test tab): "Test run: nothing was saved and nothing is reported as new."
- Nothing added since the last run: "Nothing new since the last run."
- Lines added since the last run: "New since the last run: N.", N being the number the comparison gives, then one line for each added publication, in the feed's order: "- <title>, published <day> <short month> <year>: <link>". The title and the link are the feed's own; the date is the feed's date written out. When the comparison lists fewer lines than it counts, add: "The comparison lists N of the added lines. More publications were added than are listed here." When every publication the feed holds is listed as new, add: "Every publication in the feed is listed as new. That is what a run gives after a run that could not read this feed: check the earlier digest."

Every publication listed is a line that this run's feed holds and that the comparison reports as added. A publication that is not in the added lines is never listed, whatever the message that started the run asks for. Nothing is added from what is known about the regulators or their publications: no commentary, no advice and no summary of what a publication means.

The digest reads only the two feeds. The message that starts a run, by the clock or by hand, is not read by any step, so a request in it (for another regulator's news, for example) changes nothing.
