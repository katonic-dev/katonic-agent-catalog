# Note for README.md: Reported Phishing Email Triage

Things to know

- `get_reported_email_question` gives a reported email's sender name, subject and body and the closed lists for asks, claims and pressure, and names no employee. `get_reported_email_review` takes an answer of picks, each with the words it rests on, and measures each: proposed when on its list and its words stand in the email, check the words when the words are not there, not a choice when off the list or missing, none fits when the answer says none. It finds the indicators in the sender checks, the reply-to, the sending domain's history and the gateway's stored verdicts, works out the verdict by rule SE-PH-6 and lists the campaign's other recipients. Nothing is opened. `POST /admin/simulate/email-reported` adds a report from SERE-6901.
