## Access security (system: access)

Access security: the privileged roles of the company's directory, servers and cloud, each with what it covers and its owner. Each part an agent reads sits beside these, with its own section below.

### Privileged roles

| What | Ids | Notes |
|---|---|---|
| Privileged roles | SEPR-1 to SEPR-8 | SEPR-1 Directory administrator; SEPR-2 Server administrator; SEPR-3 Cloud subscription owner; SEPR-4 Mail administrator; SEPR-5 Firewall administrator; SEPR-6 Backup operator; SEPR-7 ERP administrator; SEPR-8 Payroll administrator |

- `get_privileged_role` with `SEPR-1` gives Directory administrator.
- `get_privileged_role` with `SEPR-999` answers 404: "No privileged role with id SEPR-999. The privileged roles are SEPR-1 to SEPR-8."
