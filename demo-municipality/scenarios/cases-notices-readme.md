## Things to know

- `get_outgoing_notice` gives a notice the authority is about to send, with every paragraph as written and the heading it sits under; `get_resident_language` gives the language a resident reads as the contact team recorded it, or none; `get_plain_language_standard` gives the plain-language standard PLS-1 to PLS-8 with the headings that hold legal duties and rights and the targets. None of them rewrites or marks anything.
- `work_out_notice_figures` gives each date and amount the notice writes with its paragraph and its written forms in English, Arabic, French and Spanish, the days from the notice date to each date, the language on record, and the reading measures of the notice and of any text sent to it. It reads only.
- The save is a draft of the plain version, the translation and the table of facts; it refuses a paragraph the notice does not hold, a quote not in the paragraph a row cites, words of a row not in the version sent, and a language that is not the one on record. Nothing is sent.
- The right answers of the nine notices are kept with the seed (`seed_cases_notices.right_answers`) and served by no operation.
- No arrival: an officer names the notice by hand before it is sent.
