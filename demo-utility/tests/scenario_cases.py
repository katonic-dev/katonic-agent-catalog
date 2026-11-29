"""The case ids each built system must show on SCENARIOS.md. Each group adds its own."""

CASES: list[str] = (
    # group 1: outage and field operations
    [f"OUT-700{n}" for n in range(1, 10)] + ["OUT-7099"]
    + [f"SWP-800{n}" for n in range(1, 5)] + ["SWP-8099"]
    + [f"WO-900{n}" for n in range(1, 6)] + ["WO-9010", "WO-9099"]
    + ["REC-1211", "TS-701", "UP-4105", "UP-4117", "UP-4112", "UP-4121"]
)

# The area files whose systems are built: every case id each one names must be on the page.
BUILT_AREAS: list[str] = ["01-outage-and-field.md"]
