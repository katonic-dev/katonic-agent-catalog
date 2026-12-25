# Note for README.md: the student support system

| System | Path | What it holds | Operations |
|---|---|---|---|
| welfare | /welfare | The safeguarding procedure SP-1 to SP-6 and each safeguarding concern as recorded, without the account; the student handbook's twenty numbered sections HB-1 to HB-20 | 0 |

Things to know

- `get_safeguarding_concern_review` gives one concern with each step of the procedure measured from the times and the parts of the form. Exactly 24 hours is in time. No read gives out the account, and nothing judges a risk.
- `search_student_handbook` matches any word of three letters or more and returns each matching section whole, and says so when no word sent can be searched for; `get_handbook_section` reads one by its id. HB-9 and HB-10 give different periods to appeal, on purpose.
- Every save is a draft with earlier versions kept: nothing assesses a risk, contacts anyone or changes a concern.
