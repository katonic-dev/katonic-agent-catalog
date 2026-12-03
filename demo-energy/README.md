# Varrowby Energy (simulated)

Varrowby Energy is simulated, and so is every person, permit, asset, change, well, partner, cargo, contractor, incident, fuel site and record in this service. Nothing here describes a real company, a real field, a real regulator or a real person.

This is one small service that plays the systems of an oil, gas and energy company, so that AI agents have something realistic to read from and act on. Each system has its own OpenAPI document, its own docs page and its own MCP address. [SCENARIOS.md](SCENARIOS.md) gives every case the service holds and its right answer.

## Quick start

```
pip install -r requirements.txt
python -m uvicorn main:app --port 8080
```

Tests: `pip install -r requirements-dev.txt` then `pytest`.
