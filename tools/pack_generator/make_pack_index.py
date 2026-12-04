"""Write <pack>/README.md, the index page of a pack, from the agent folders that are written and the specs' index lines.

    python tools/pack_generator/make_pack_index.py <service folder>

The page is <service>/tools/PACK-README.template.md with five things filled in: @@count@@ (the number of agents, in
words), @@kinds@@ (how many are workflows of fixed steps, how many of those have a model step, how many are chat
agents), @@model_line@@ and @@chat_line@@ (the two sentences of pack.yaml, each only when the pack has such an agent)
and @@rows@@ (the table, one row for each agent, under the areas of pack.yaml in their order).

An agent's row takes its name, type and form from its agent.yaml and its sentence from the index_line of its spec:
specs/<agent>.yaml, or specs/handwritten/<agent>.yaml for an agent written by hand, such as a chat agent, whose spec
holds its id and index_line only. An agent folder that no area lists stops the script.
"""
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
WORDS = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen",
         "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
TENS = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}


def number(n: int) -> str:
    if n < len(WORDS):
        return WORDS[n]
    return TENS[n // 10] + ("-" + WORDS[n % 10] if n % 10 else "")


def type_and_form(agent: dict) -> str:
    return "%s, %s" % (agent["type"].capitalize(), agent["form"])


def page(service: Path) -> tuple:
    tools = service / "tools"
    pack = yaml.safe_load((tools / "pack.yaml").read_text(encoding="utf-8"))
    index, specs = pack["index"], tools / "specs"
    agents_dir = REPO / pack["pack"] / "agents"
    present = {p.parent.name: yaml.safe_load(p.read_text(encoding="utf-8")) for p in agents_dir.glob("*/agent.yaml")}
    areas = [(a["area"], a.get("agents") or []) for a in index.get("areas") or []]
    stray = sorted(set(present) - {a for _, ids in areas for a in ids})
    if stray:
        raise SystemExit(f"agent folders that no area of {tools / 'pack.yaml'} lists: {stray}")
    rows, n = [], 0
    model_steps, chat = [], []
    for area, ids in areas:
        here = [a for a in ids if a in present]
        if not here:
            continue
        rows.append(f"| | **{area}** | | |")
        for ident in here:
            n += 1
            agent = present[ident]
            spec_path = specs / f"{ident}.yaml"
            if not spec_path.exists():  # an agent written by hand, such as a chat agent, has its index line only
                spec_path = specs / "handwritten" / f"{ident}.yaml"
            if not spec_path.exists():
                raise SystemExit(f"{ident}: no spec in {specs} and none in {specs / 'handwritten'}")
            spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
            rows.append(f"| {n} | [{agent['name']}](agents/{ident}/) | {spec['index_line']} | {type_and_form(agent)} |")
            if spec.get("kind") == "model":
                model_steps.append(agent["name"])
            if agent["type"] == "conversational":
                chat.append(agent["name"])
    workflows = n - len(chat)
    kinds = f"**{number(workflows).capitalize()} workflow{'s' if workflows != 1 else ''} of fixed steps"
    kinds += f"{', ' + number(len(model_steps)) + ' of them with a model step' if model_steps else ''}"
    kinds += f"{', and ' + number(len(chat)) + ' chat agent' + ('s' if len(chat) > 1 else '') if chat else ''}.**"
    values = {
        "count": number(n).capitalize(), "kinds": kinds, "rows": "\n".join(rows),
        "model_line": " " + " ".join(index["model_line"].split()) if model_steps and index.get("model_line") else "",
        "chat_line": (" " + " ".join(index["chat_line"].split()).replace("@@chat@@", ", ".join(chat))
                      if chat and index.get("chat_line") else ""),
    }
    text = (tools / "PACK-README.template.md").read_text(encoding="utf-8")
    for key, value in values.items():
        if f"@@{key}@@" not in text:
            raise SystemExit(f"{tools / 'PACK-README.template.md'} holds no @@{key}@@")
        text = text.replace(f"@@{key}@@", value)
    return REPO / pack["pack"] / "README.md", text, n


def main(service: Path) -> int:
    out, text, n = page(service)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out.relative_to(REPO).as_posix()}: {n} agents")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    sys.exit(main(Path(sys.argv[1]).resolve()))
