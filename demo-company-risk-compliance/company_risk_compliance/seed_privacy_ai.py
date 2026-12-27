"""Seed of the AI part of the privacy and AI governance system: the AI system inventory RXAI-1 to RXAI-8, the use-case
questions RXUQ-1 to RXUQ-8 with each system's answers, the criteria of the simulated Meridia Artificial Intelligence
Act RXAC-1 to RXAC-8 that each answer may touch, the controls of the company's AI management standard AM-1 to AM-6
with the evidence on file RXAE-1 to RXAE-12, the classification rules RX-AC-1 to RX-AC-5 and the classification
requests RXCQ-9301 to RXCQ-9308.

Before an AI system is used, its owner answers the use-case questions, and the AI governance committee classifies it
under the simulated Meridia Artificial Intelligence Act. AI System Risk Classification Preparation reads one request
with every answer measured against the criteria. The committee classifies; nothing here proposes a class.
"""

from __future__ import annotations

from datetime import date

from .seed_common import d_ago

RULES = [
    ("RX-AC-1", "Each answer", "Each use-case answer is set against the criteria of the Act it may touch."),
    ("RX-AC-2", "Prohibited practices", "An answer that touches a prohibited practice of Part 2 of the Act is named "
     "first."),
    ("RX-AC-3", "Unanswered", "A question with no answer is named; the criteria it may touch cannot be set aside."),
    ("RX-AC-4", "Controls evidenced", "The controls of the company's AI management standard with evidence on file for "
     "the system are listed, with the document."),
    ("RX-AC-5", "No class", "The AI governance committee classifies the system. The preparation proposes no class."),
]
# question, words
QUESTIONS = [
    ("RXUQ-1", "Does the system score people on their social behaviour, for treatment unrelated to it?"),
    ("RXUQ-2", "Does the system infer the emotions of employees at work?"),
    ("RXUQ-3", "Is the system used to recruit, promote, assign work to or dismiss workers?"),
    ("RXUQ-4", "Does the system assess people's credit or their access to essential services?"),
    ("RXUQ-5", "Is the system a safety component of machinery or a vehicle?"),
    ("RXUQ-6", "Does the system talk with people who may not know it is an AI system?"),
    ("RXUQ-7", "Does the system generate text, images or audio published to the public?"),
    ("RXUQ-8", "Does the system sort people into groups by their biometric data?"),
]
# criterion of the Act, part, words, the question that touches it on a yes
CRITERIA = [
    ("RXAC-1", "prohibited practice", "Part 2, section 3(a): social scoring", "RXUQ-1"),
    ("RXAC-2", "prohibited practice", "Part 2, section 3(b): emotion recognition at work", "RXUQ-2"),
    ("RXAC-3", "high-risk area", "Schedule 3, area 1: employment and the management of workers", "RXUQ-3"),
    ("RXAC-4", "high-risk area", "Schedule 3, area 2: credit and essential services", "RXUQ-4"),
    ("RXAC-5", "high-risk area", "Schedule 2: safety components of machinery and vehicles", "RXUQ-5"),
    ("RXAC-6", "transparency duty", "Part 4, section 12(1): people told they are dealing with an AI system", "RXUQ-6"),
    ("RXAC-7", "transparency duty", "Part 4, section 12(2): generated content marked as such", "RXUQ-7"),
    ("RXAC-8", "prohibited practice", "Part 2, section 3(c): sorting people by biometric data", "RXUQ-8"),
]
CONTROLS = [
    ("AM-1", "AI policy approved for the system"), ("AM-2", "Impact assessment of the system"),
    ("AM-3", "Data quality checked"), ("AM-4", "Human oversight named"), ("AM-5", "Events logged"),
    ("AM-6", "Incident handling set up"),
]
# AI system, name, owner, the system it runs in, current version, answers to RXUQ-1..8 (yes / no / None)
SYSTEMS = [
    ("RXAI-1", "CV screening assistant", "EMP-3017", "RXS-2", "2.1", ["no", "no", "yes", "no", "no", "no", "no", None]),
    ("RXAI-2", "Customer service chat assistant", "EMP-3043", "RXS-3", "1.4", ["no", "no", "no", "no", "no", "yes", "no",
                                                                            "no"]),
    ("RXAI-3", "Press vision guard", "EMP-3024", None, "3.0", ["no", "no", "no", "no", "yes", "no", "no", "no"]),
    ("RXAI-4", "Invoice coding model", "EMP-3002", "RXS-1", "1.2", ["no", "no", "no", "no", "no", "no", "no", "no"]),
    ("RXAI-5", "Workforce mood monitor", "EMP-3017", None, "0.3", ["no", "yes", "no", "no", "no", "no", "no", "no"]),
    ("RXAI-6", "Customer credit limit model", "EMP-3010", "RXS-1", "1.0", ["no", "no", "no", "yes", "no", "no", "no",
                                                                         "no"]),
    ("RXAI-7", "Shift allocation model", "EMP-3033", "RXS-5", "1.3", ["no", "no", "yes", "no", "no", "no", "no", "no"]),
    ("RXAI-8", "Forklift collision warning", "EMP-3034", None, "2.0", ["no", "no", "no", "no", "yes", "no", "no", "no"]),
]
# evidence, AI system, control, document, dated (days before the company date)
EVIDENCE = [
    ("RXAE-1", "RXAI-1", "AM-1", "AI policy approval for the CV screening assistant", 200),
    ("RXAE-2", "RXAI-1", "AM-4", "Recruiter review step of the CV screening assistant", 150),
    ("RXAE-3", "RXAI-2", "AM-1", "AI policy approval for the chat assistant", 320),
    ("RXAE-4", "RXAI-2", "AM-5", "Conversation log settings of the chat assistant", 300),
    ("RXAE-5", "RXAI-3", "AM-1", "AI policy approval for the press vision guard", 400),
    ("RXAE-6", "RXAI-3", "AM-3", "Image set quality report of the press vision guard", 380),
    ("RXAE-7", "RXAI-3", "AM-4", "Operator override procedure of the press vision guard", 380),
    ("RXAE-8", "RXAI-3", "AM-6", "Incident procedure of the press vision guard", 360),
    ("RXAE-9", "RXAI-4", "AM-1", "AI policy approval for the invoice coding model", 250),
    ("RXAE-10", "RXAI-6", "AM-2", "Impact assessment of the credit limit model", 90),
    ("RXAE-11", "RXAI-6", "AM-3", "Data quality report of the credit limit model", 95),
    ("RXAE-12", "RXAI-7", "AM-1", "AI policy approval for the shift allocation model", 210),
]
# request, AI system
REQUESTS = [("RXCQ-9301", "RXAI-1"), ("RXCQ-9302", "RXAI-2"), ("RXCQ-9303", "RXAI-5"), ("RXCQ-9304", "RXAI-4"),
            ("RXCQ-9305", "RXAI-6"), ("RXCQ-9306", "RXAI-3"), ("RXCQ-9307", "RXAI-7"), ("RXCQ-9308", "RXAI-8")]
STATUS = "awaiting the AI governance committee"
ARRIVALS = [0, 4]


def build(today: date) -> dict:
    return {
        "pv_ai_rules": {i: {"id": i, "title": t, "words": w} for i, t, w in RULES},
        "pv_ai_questions": {q: {"id": q, "words": w} for q, w in QUESTIONS},
        "pv_ai_criteria": {c: {"id": c, "kind": k, "words": w, "question_id": q} for c, k, w, q in CRITERIA},
        "pv_ai_controls": {c: {"id": c, "title": t} for c, t in CONTROLS},
        "pv_ai_systems": {a: {"id": a, "name": n, "owner_id": o, "system_id": s, "version": v,
                              "answers": [{"question_id": q, "answer": ans} for (q, _), ans in zip(QUESTIONS, answers)]}
                          for a, n, o, s, v, answers in SYSTEMS},
        "pv_ai_evidence": {e: {"id": e, "ai_system_id": a, "control_id": c, "document": t, "dated": d_ago(today, n)}
                           for e, a, c, t, n in EVIDENCE},
        "pv_classification_requests": {r: {"id": r, "ai_system_id": a, "status": STATUS} for r, a in REQUESTS},
    }


def counts(d: dict) -> dict:
    return {"AI systems": len(d.get("pv_ai_systems", {})),
            "classification requests": len(d.get("pv_classification_requests", {}))}


def _arrive(store, n: int):
    """A new classification request: one on file, asked again."""
    rid0, ai = REQUESTS[ARRIVALS[n % len(ARRIVALS)]]
    rid = f"RXCQ-{9901 + n}"
    store.data["pv_classification_requests"][rid] = {"id": rid, "ai_system_id": ai, "status": STATUS}
    name = store.data["pv_ai_systems"][ai]["name"]
    return rid, f"The owner of the {name} asked for it to be classified, in {rid}. It awaits the committee."


EVENTS = {"classification-request": _arrive}
