## Security monitoring (system: monitoring)

The security monitoring system: the log sources the security team collects, each with its kind and its owner. Each part an agent reads sits beside these, with its own section below.

### Log sources

| What | Ids | Notes |
|---|---|---|
| Log sources | SELS-1 to SELS-6 | SELS-1 Endpoint agent; SELS-2 Directory sign-in log; SELS-3 Mail gateway log; SELS-4 Cloud audit log; SELS-5 Firewall log; SELS-6 Data loss tool |

- `get_log_source` with `SELS-1` gives Endpoint agent.
- `get_log_source` with `SELS-999` answers 404: "No log source with id SELS-999. The log sources are SELS-1 to SELS-6."
