# Note for README.md: Phishing Reporter Reply

Things to know

- `get_confirmed_verdict_replies` gives one confirmed verdict whole with a reply worked out for each report of its campaign: reply drafted in the approved wording, already replied, one reply covers it for a second report by the same person, or no approved wording. `save_reporter_reply_set` saves a draft for the security analyst and sends nothing. `POST /admin/simulate/verdict-confirmed` adds a confirmed verdict from SEVC-6901.
