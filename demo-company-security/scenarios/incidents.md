## Security incident register (system: incidents)

The security incident register: the severity levels an incident is given, each with what it means. Each part an agent reads sits beside these, with its own section below.

### Severity levels

| What | Ids | Notes |
|---|---|---|
| Severity levels | SESV-1 to SESV-4 | SESV-1 Severity 1; SESV-2 Severity 2; SESV-3 Severity 3; SESV-4 Severity 4 |

- `get_severity_level` with `SESV-1` gives Severity 1.
- `get_severity_level` with `SESV-999` answers 404: "No severity level with id SESV-999. The severity levels are SESV-1 to SESV-4."
