## Mail protection (system: mail)

Mail protection: the mail gateway and the report box, with the approved reply wording for each verdict. Each part an agent reads sits beside these, with its own section below.

### Reply wordings

| What | Ids | Notes |
|---|---|---|
| Reply wordings | SERW-1 to SERW-4 | SERW-1 phishing; SERW-2 spam; SERW-3 safe; SERW-4 simulation |

- `get_reply_wording` with `SERW-1` gives phishing.
- `get_reply_wording` with `SERW-999` answers 404: "No reply wording with id SERW-999. The reply wordings are SERW-1 to SERW-4."
