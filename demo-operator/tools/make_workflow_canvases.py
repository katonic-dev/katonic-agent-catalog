"""Write workflow.canvas.yaml for each telecom workflow agent, from its workflow/ folder.

The canvas is the file the workflow builder's YAML editor takes: paste it into a blank workflow and press Apply. It is
written from three things that are already in the agent's folder, so it cannot drift from them:

- the step table of workflow/README.md (the order, the kind and the tool of each step, and a tool's arguments),
- the code-step files of workflow/ (the text of each Code step) and the model's prompt in workflow/README.md,
- the form of workflow.yaml (the field the Request step asks for).

A save's body is written out field by field from the operator's own OpenAPI document, because the builder gives a tool
its body's fields as separate arguments.

Run from demo-operator:  python tools/make_workflow_canvases.py [agent ...]
A canvas ends at the Result step. An Approve step and what follows it are added in the builder: the README says how.
"""
import json
import re
import sys
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from conftest import ALL_SYSTEMS, make_env  # noqa: E402
from operator_demo.app import create_app  # noqa: E402

AGENTS = ROOT.parent / "telecom" / "agents"
HAND_WRITTEN = {"trouble-ticket-enrichment"}  # its canvas was written by hand first and is the model for the rest
HEADER = """# The canvas of this workflow in the form the workflow builder reads. It is written by
# demo-operator/tools/make_workflow_canvases.py from this folder's workflow/ files: change those and run the tool again.
#
# To use it: New agent, "Automate a process", "Blank workflow", open YAML, put this text in place of what is there and
# press Apply. Then open each Tool step and pick its tool on your own connection to the invented operator: the step's
# title and its arguments are already set. Check the arguments after you pick a tool, since the builder may reset them.
"""


def slug(title):
    return "n_" + re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def body_fields():
    """operationId -> the fields of its request body, from the operator's own OpenAPI documents."""
    client = TestClient(create_app(make_env()))
    fields = {}
    for system in ALL_SYSTEMS:
        doc = client.get(f"/{system}/openapi.json").json()
        schemas = doc.get("components", {}).get("schemas", {})
        for item in doc["paths"].values():
            for op in item.values():
                content = (op.get("requestBody") or {}).get("content", {}).get("application/json", {})
                ref = (content.get("schema") or {}).get("$ref")
                if ref:
                    fields[op["operationId"]] = list(schemas[ref.split("/")[-1]].get("properties", {}))
                elif "operationId" in op:  # a read: the names it takes in its address and its query
                    fields[op["operationId"]] = [p["name"] for p in op.get("parameters", []) if p.get("in") in ("query", "path")]
    return fields


def step_rows(readme):
    rows = []
    for line in readme.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[0].isdigit():
            rows.append({"n": int(cells[0]), "title": cells[1], "kind": cells[2].lower(), "uses": cells[3]})
    return rows


def prompts(readme):
    part = readme.split("## The model's prompt", 1)
    return re.findall(r"```text\n(.*?)\n```", part[1].split("\n## ", 1)[0], re.S) if len(part) == 2 else []


def build(agent, bodies):
    folder = AGENTS / agent
    readme = (folder / "workflow" / "README.md").read_text(encoding="utf-8")
    flow = yaml.safe_load((folder / "workflow.yaml").read_text(encoding="utf-8"))
    field = flow["form"][0]
    label = field["label"] + (": " + ", ".join(field["choices"]) if field.get("choices") else ", for example " + str(field.get("example", "")))
    rows, notes = step_rows(readme), []
    code_text = {p.name: p.read_text(encoding="utf-8") for p in sorted((folder / "workflow").glob("code-step-*.py.txt"))}
    wanted = []  # the step names the code files use, in order of first use
    for text in code_text.values():
        for name in re.findall(r"(?:\{\{|\$)(n_[a-z_]+)", text):
            if name not in wanted:
                wanted.append(name)

    ids, used = {}, set()
    for row in rows:
        if row["kind"] in ("approve", "approval"):
            notes.append(f"step {row['n']} ({row['title']}) and the steps after it are not in the canvas: add them in the builder")
            rows = [r for r in rows if r["n"] < row["n"]]
            break
    for row in rows:
        if row["kind"] == "request":
            ids[row["n"]] = "n_trigger"
        elif row["kind"] == "output":
            ids[row["n"]] = "n_output"
        elif row["kind"] == "tool":
            tool = re.search(r"`([a-z_]+)`", row["uses"]).group(1)
            row["tool"] = tool
            name = "n_" + tool
            ids[row["n"]] = name
        else:
            ids[row["n"]] = slug(row["title"])
        used.add(ids[row["n"]])

    # a model step is named by the code that reads its answer, which may be shorter than its title
    spare = [w for w in wanted if w not in used]
    for row in rows:
        if row["kind"] == "tool" and ids[row["n"]] not in wanted and spare:  # one tool read more than once
            ids[row["n"]] = spare.pop(0)
    for row in rows:
        if row["kind"] == "llm" and ids[row["n"]] not in wanted and spare:
            ids[row["n"]] = spare.pop(0)

    def refs(text):
        return re.sub(r"\$<step (\d+)>", lambda m: "$" + ids[int(m.group(1))], text)

    the_prompts, nodes = prompts(readme), []
    for row in rows:
        node = {"id": ids[row["n"]], "title": row["title"]}
        if row["kind"] == "request":
            node.update(kind="in", title="Request", config={"inputs": [{"id": field["id"], "type": "text", "label": label, "required": True}]})
        elif row["kind"] == "output":
            last_code = [r for r in rows if r["kind"] == "code"][-1]
            node.update(kind="out", title="Result", config={"shape": "$%s.result" % ids[last_code["n"]], "sideEffect": "none"})
        elif row["kind"] == "code":
            name = re.search(r"`(code-step-[^`]+\.py\.txt)`", row["uses"]).group(1)
            text = code_text[name]
            if "r'''$trigger.message'''" in text:  # the form's field reaches the step beside the note a person types
                text = text.replace("r'''$trigger.message'''", "r'''$trigger.message $trigger.%s'''" % field["id"])
            node.update(kind="code", config={"language": "python", "code": text})
        elif row["kind"] == "llm":
            if not the_prompts:
                notes.append(f"step {row['n']} has no prompt in the README")
            node.update(kind="llm", config={"tier": "reasoning", "temperature": 0, "prompt": refs(the_prompts.pop(0)) if the_prompts else ""})
        elif row["kind"] == "tool":
            found = re.search(r"arguments `(\{.*?\})`", row["uses"])
            args = json.loads(refs(found.group(1))) if found else {}
            whole = re.search(r"arguments `(\$<step \d+>\.json)` as the whole arguments", row["uses"])
            if whole:  # one step's JSON is every argument: the builder takes them name by name
                args = {f: f"{refs(whole.group(1))}.{f}" for f in bodies.get(row["tool"], [])}
            if isinstance(args.get("body"), str) and row["tool"] in bodies:
                source = args.pop("body")
                args.update({f: f"{source}.{f}" for f in bodies[row["tool"]]})
            elif "body" in args:
                notes.append(f"step {row['n']} ({row['tool']}): its body is not one step's JSON; set its arguments in the builder")
            node.update(kind="tool", config={"args": json.dumps(args)})
        else:
            notes.append(f"step {row['n']}: a step of the kind {row['kind']!r} is not written; add it in the builder")
            continue
        nodes.append(node)

    have = {n["id"] for n in nodes}
    missing = [w for w in wanted if w not in have]
    if missing:
        notes.append("the code files use step names the canvas does not have: " + ", ".join(missing))
    for i, node in enumerate(nodes):
        node.update(position={"x": 120 + 260 * i, "y": 240}, width=None, sub="", badge=None)
    edges = [{"id": f"e{i + 1}", "source": a["id"], "target": b["id"], "source_handle": "right", "target_handle": "left",
              "label": None, "animated": False, "condition": None} for i, (a, b) in enumerate(zip(nodes, nodes[1:]))]
    canvas = {"type": "workflow_dag", "version": 1, "canvas": {"width": 380 + 260 * len(nodes), "height": 460}, "nodes": nodes, "edges": edges}
    return canvas, notes


def text_of(canvas):
    return HEADER + yaml.safe_dump(canvas, sort_keys=False, allow_unicode=True, width=10000)


def agents_with_steps():
    return sorted(p.parent.parent.name for p in AGENTS.glob("*/workflow/step.py") if p.parent.parent.name not in HAND_WRITTEN)


if __name__ == "__main__":
    bodies = body_fields()
    for agent in sys.argv[1:] or agents_with_steps():
        canvas, notes = build(agent, bodies)
        (AGENTS / agent / "workflow.canvas.yaml").write_text(text_of(canvas), encoding="utf-8", newline="\n")
        print(f"{agent}: {len(canvas['nodes'])} steps" + "".join("\n    note: " + n for n in notes))
