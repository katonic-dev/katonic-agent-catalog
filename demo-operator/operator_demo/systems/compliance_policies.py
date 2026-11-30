"""Compliance, the policy part: the staff policies and procedures POL-11 to POL-15 as numbered sections, a search that
matches any word, and the read of one policy or one section."""

from __future__ import annotations

import copy

from fastapi import Path, Query

from ..common import Ctx, listing, not_found, reg

SMALL_WORDS = frozenset(
    "a an the of on at in to for is are was were be been it its and or not no do does did what when where which who whom how why "
    "with that this these those from by as if i me we you my our your should can could will would may must long much many there "
    "have has had about any than then so before after allowed".split())

LIBRARY = ("The policies are POL-11 Acceptable use of the operator's equipment, POL-12 Expenses, POL-13 Working on site, POL-14 "
           "Customer data handling and POL-15 Gifts and hospitality. Section 1 of each names the team that decides a case under it "
           "and who settles a point on which two policies differ. There is no other policy.")


def _split(text: str) -> list[str]:
    return [w for w in "".join(c.lower() if c.isalnum() else " " for c in text).split() if w]


def _root(word: str) -> str:
    """A word without its plural s, so that gifts finds gift."""
    return word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word


def register(app, ctx: Ctx) -> None:
    st = ctx.store

    def d() -> dict:
        return st.data

    pol_p = Path(..., description="The policy's id, for example POL-12.")

    def policy_or_404(pid: str) -> dict:
        p = d()["cp_policies"].get(pid.strip().upper())
        if p is None:
            raise not_found("policy", pid, f"{LIBRARY} Nothing else was looked up.")
        return p

    def view(p: dict) -> dict:
        return {**copy.deepcopy(p), "section_count": len(p["sections"]),
                "cite_as": f"{p['id']} section <number>, for example {p['id']} section {p['sections'][0]['number']}"}

    @reg(app, "get", "/policies", "search_policies", "Search the staff policies and procedures",
         "Search the operator's five staff policies, POL-11 to POL-15. Send words in text. A policy matches when one of its "
         "sections holds any one of the words: never all the words. Small words such as the, of, may and not are left out, and a "
         "plural finds its singular. With no text every policy is listed. The answer gives each matching policy whole: its id, "
         "title, the team that decides a case under it, its owner by role, its purpose in one sentence, its version, and every "
         "section with its number (for example 3.2), heading and text. For each policy it also gives words_matched and "
         "sections_matched, the numbers of the sections that hold a matched word. The policies that hold the most of the words "
         "come first. A policy that shares a word with a question is not for that reason about the question: read the sections "
         "before using one. The policies are silent on some things on purpose, and two of them say different things on one "
         "matter. When nothing matches, the answer is an empty list with a sentence that says what was looked for. This "
         "operation reads only.")
    def search_policies(text: str = Query("", description="Words to look for, for example meal receipt. Any one word matches. "
                                                          "Leave empty to list every policy.")):
        all_words = _split(text)
        used = [w for w in dict.fromkeys(all_words) if w not in SMALL_WORDS]
        ignored = [w for w in dict.fromkeys(all_words) if w in SMALL_WORDS]
        roots = {_root(w): w for w in used}
        searched = {"text": text.strip(), "words_used": used, "small_words_left_out": ignored}
        policies = list(d()["cp_policies"].values())
        if not text.strip():
            items = [{**view(p), "words_matched": [], "sections_matched": []} for p in policies]
            return listing(items, searched_for=searched, words_not_found=[], library=LIBRARY,
                           sentence=f"No words were sent, so every policy is listed: {len(items)} policies.")
        ranked = []
        for p in policies:
            found, sections = [], []
            for s in p["sections"]:
                held = {_root(w) for w in _split(s["heading"] + " " + s["text"])}
                hits = [roots[r] for r in roots if r in held]
                if hits:
                    sections.append(s["number"])
                    found += [w for w in hits if w not in found]
            if found:
                ranked.append((-len(found), p["id"], {**view(p), "words_matched": found, "sections_matched": sections}))
        ranked.sort(key=lambda row: row[:2])
        items = [row[2] for row in ranked]
        everything = {w for item in items for w in item["words_matched"]}
        missing = [w for w in used if w not in everything]
        if not used:
            sentence = "The text held only small words, which are left out, so nothing was looked for."
        elif items:
            sentence = (f"Policies that hold at least one of the words {', '.join(used)}: {', '.join(i['id'] for i in items)}. "
                        "Sharing a word does not make a policy about the question."
                        + (f" No policy holds: {', '.join(missing)}." if missing else ""))
        else:
            sentence = f"No policy holds any of the words {', '.join(used)}. Nothing was found: that is an answer."
        return listing(items, searched_for=searched, words_not_found=missing, library=LIBRARY, sentence=sentence)

    @reg(app, "get", "/policies/{policy_id}", "get_policy_section", "Get one section of a policy, or the whole policy",
         "Read a staff policy. With section, the answer gives that one section: the policy's id, title, the team that decides a "
         "case under it, and the section's number, heading and text, with cite_as (for example POL-12 section 3.2) and the numbers "
         "and headings of the policy's other sections. With no section, the answer gives the whole policy with every section in "
         "order. Section 1 of every policy names the team that decides a case under it and who settles a point on which two "
         "policies differ. A lower case id is accepted. A policy or a section the system does not hold answers 404 with a sentence "
         "that writes out what was asked for and lists the sections the policy has. This operation reads only.")
    def get_policy_section(policy_id: str = pol_p,
                           section: str = Query("", description="The section's number, for example 3.2. Leave empty to read the whole policy.")):
        p = policy_or_404(policy_id)
        wanted = section.strip().lower().replace("section", "").strip().strip(".").strip()
        if not wanted:
            return view(p)
        found = next((s for s in p["sections"] if s["number"] == wanted), None)
        if found is None:
            raise not_found("section", f"{section.strip()} in {p['id']}",
                            f"{p['id']} has these sections: {', '.join(s['number'] for s in p['sections'])}. Nothing else was looked up.")
        return {"id": p["id"], "title": p["title"], "deciding_team": p["deciding_team"], "version": p["version"],
                "section": copy.deepcopy(found), "cite_as": f"{p['id']} section {found['number']}",
                "other_sections": [{"number": s["number"], "heading": s["heading"]} for s in p["sections"] if s["number"] != found["number"]]}
