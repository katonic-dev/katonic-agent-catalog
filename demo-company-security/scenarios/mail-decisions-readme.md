# Note for README.md: who decides in the mail protection system

Things to know

- `get_mail_authority_rules` gives the rules of who decides on a change in this system, with the person who holds each. A holder who depends on the record, the analyst who confirmed the verdict, is named by the refusal of the change.
- `confirm_email_verdict` and `send_reporter_replies` are changes made by a member of staff, and are given to no agent. The first confirms the verdict on a reported email for its whole campaign, closes the reports and opens the confirmed verdict from SEVC-6991 with its campaign reports from SECR-6991. The second records the replies as sent, in the approved wording, one for each person. No real message is sent.
- A decision is held in the field `decision` of each reported email of the campaign and of the confirmed verdict, with the status, and the reads show it. A record with no decision holds no such field.
