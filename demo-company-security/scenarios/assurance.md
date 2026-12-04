## Security assurance (system: assurance)

Security assurance: the security policy library, each policy with its owner. Each part an agent reads sits beside these, with its own section below.

### Policies

| What | Ids | Notes |
|---|---|---|
| Policies | SEPL-1 to SEPL-8 | SEPL-1 Information security policy; SEPL-2 Access control standard; SEPL-3 Vulnerability management standard; SEPL-4 Incident response standard; SEPL-5 Data handling standard; SEPL-6 Supplier security standard; SEPL-7 Logging and monitoring standard; SEPL-8 Acceptable use standard |

- `get_policy` with `SEPL-1` gives Information security policy.
- `get_policy` with `SEPL-999` answers 404: "No policy with id SEPL-999. The policies are SEPL-1 to SEPL-8."
