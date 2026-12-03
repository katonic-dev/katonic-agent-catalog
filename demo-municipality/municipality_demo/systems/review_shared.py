"""Small pieces the council, parking, housing, finance and records systems share: one measure of a rule, the sentence
that lists the rules by standing, and the answer of a save of a draft."""

from __future__ import annotations

from .licensing_shared import join


def measure(rules: dict, rule: str, standing: str, sentence: str, source: str, **facts) -> dict:
    """One rule measured: its id, its title as the rules give it, a standing, the system's sentence, the record the fact
    comes from and the facts the standing turns on."""
    return {"rule": rule, "title": (rules.get(rule) or {}).get("title"), "standing": standing, "sentence": sentence,
            "source": source, "facts": facts}


def standings_sentence(measures: list[dict]) -> str:
    by: dict = {}
    for m in measures:
        by.setdefault(m["standing"], []).append(m["rule"])
    return "; ".join(f"{s.capitalize()}: {join(r)}" for s, r in by.items()) + "."


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"
