# Note for README.md: Security Case Escalation Summary

Things to know

- `get_escalation_question` gives an escalation's question. `get_escalation_review` takes an answer of picks, each with the words of the analyst's note it rests on, and gives one measure for each rule SE-ES-1 to SE-ES-5: the reason, the step taken, the open question, the evidence held and the evidence missing. `POST /admin/simulate/case-escalated` adds an escalation from SEES-9191.
