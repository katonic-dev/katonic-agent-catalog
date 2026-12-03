"""Each check the company serves: its case read, each case with the proposal its rules give, and an id not held.
Written from the agents' specs; each agent adds its row."""

CHECKS = {
    "permit_review": ("/operations/permits/%s/review", {
        "PTW-4101": "for the area authority, ready for review",
        "PTW-4102": "for the area authority, items missing before review",
        "PTW-4103": "for the area authority, items missing before review",
        "PTW-4104": "for the area authority, conflicting work to resolve",
        "PTW-4105": "for the area authority, items missing before review",
        "PTW-4106": "for the area authority, the rules are silent",
    }, "PTW-4199"),
    "change_review": ("/operations/changes/%s/review", {
        "MOC-3101": "for the change authority, ready for decision",
        "MOC-3102": "for the change authority, items missing before decision",
        "MOC-3103": "for the change authority, items missing before decision",
        "MOC-3104": "for the change authority, items missing before decision",
        "MOC-3105": "for the change authority, the procedure is silent",
    }, "MOC-3199"),
}
