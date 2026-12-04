# Note for README.md: Threat Intelligence Briefing

Things to know

- `get_briefing_question` gives a weekly briefing's question. `get_briefing_review` takes an answer of picks, one for each report with the words it rests on, and gives one measure for each rule SE-TB-1 to SE-TB-4: each report's technique with its threat profile, priority and detection rules, and the points for the briefing. `POST /admin/simulate/intelligence-week-closed` adds a briefing from SEBF-9891.
