# Note for README.md: Data Protection Impact Assessment Preparation

Things to know

- `get_impact_assessment_question` gives a project's brief B1 onwards and the vendor's documents V1 onwards. `get_impact_assessment_review` takes an answer with a pick for each of purpose, data, processor and retention (or none) and measures each: proposed, check the words, not a choice, open question or check the source; it names special category data and a transfer outside Meridia. `POST /admin/simulate/impact-assessment` adds an assessment from RXDA-9901.
