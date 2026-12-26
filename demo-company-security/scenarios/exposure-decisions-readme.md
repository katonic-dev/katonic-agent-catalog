# Note for README.md: who decides in the exposure management system

Things to know

- `get_exposure_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. The review memo on an exception goes to the head of information security in every case. The vulnerability management lead decides on the exception, and for a critical system the head of information security approves it as well.
- `decide_exception_request` (change) approves or refuses an exception request on a saved memo. An approval is refused when a rule SE-EX-1 to SE-EX-5 is not met, and an exception on a critical system is granted when two people have approved it. The fix ranking and the remediation requests do not read exceptions.
- `accept_fix_shortlist` (change) accepts a saved shortlist whose ranks agree with the ranking of the records and makes the accepted shortlist, from SESL-5991. A save takes the marks as they are sent, so a wrong rank is caught at the acceptance.
- `record_retest_result` (change) records a retest that passed or failed on a finding whose fix ticket is closed. A failed retest needs a reason.
