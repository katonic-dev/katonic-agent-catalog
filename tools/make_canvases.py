"""Write workflow.canvas.yaml for each workflow agent of a pack, from the agent's workflow/ folder.

The canvas is the file the workflow builder's YAML editor takes: paste it into a blank workflow and press Apply. It is
written from three things that are already in the agent's folder, so it cannot drift from them:

- the step table of workflow/README.md (the order, the kind and the title of each step, a tool's name and its arguments
  as the table gives them, and which step the Result gives out),
- the code-step files of workflow/ (the text of each Code step) and the model's prompt in workflow/README.md,
- the form of workflow.yaml (the fields the Request step asks for).

A step of the kind Agent hands part of the job to a published chat agent, the model agent whose instructions are the
folder's instructions.md. Its row in the table gives the message it is handed, as "message `...`", and may give a
timeout as "timeout N seconds". Where a pack names a folder of step specs (agent_specs, or spec, which gives every
step) and the agent has a spec there, the spec's agent node of the same title gives the message, the name shown on the step and the timeout, and a table that
gives another message is a fault. The canvas carries a placeholder for the agent's id: the id of the published agent,
picked on your own cluster. A later step reads the agent's reply as $<the agent step>.text.

    py tools/make_canvases.py <pack> [agent ...]          write the canvas of every workflow agent of the pack, or of those named
    py tools/make_canvases.py <pack> --check [agent ...]  write nothing; exit 1 if a canvas on file is not what this writes

An agent is a workflow agent when it has a workflow/ folder. A pack's canvases are written only when every one of them
can be written from the folder alone: if a step table gives a Tool step no arguments as JSON, a Code step a file that is
not there, or a code file a step name the table does not give, nothing of that pack is written and the faults are named.

Telecom keeps its own entry point, demo-operator/tools/make_workflow_canvases.py, and the rules it was written with:
its canvas ends before an Approve step (a model-led agent, whose agent.yaml names model_agents, keeps its Approve
steps and the steps after them, as every other pack does), its Request step asks for the form's first field only, the form's field is
pasted into a first Code step beside the message, and a save's body is written out field by field from the simulated
operator's own OpenAPI document. Every other pack keeps its Approve steps and the steps after them, asks for every
field of the form, and pastes each code file exactly as it is.
"""
import json
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent

TELECOM_HEADER = """# The canvas of this workflow in the form the workflow builder reads. It is written by
# demo-operator/tools/make_workflow_canvases.py from this folder's workflow/ files: change those and run the tool again.
#
# To use it: New agent, "Automate a process", "Blank workflow", open YAML, put this text in place of what is there and
# press Apply. Then open each Tool step and pick its tool on your own connection to the simulated operator: the step's
# title and its arguments are already set. Check the arguments after you pick a tool, since the builder may reset them.
"""

APPROVE_NOTE = """# Open each Approve step and set who may approve, how they are told and how long it waits: the builder reads none of
# the text written there.
"""

HEADER = """# The canvas of this workflow in the form the workflow builder reads. It is written by
# tools/make_canvases.py from this folder's workflow/ files: change those and run the tool again.
#
# To use it: New agent, "Automate a process", "Blank workflow", open YAML, put this text in place of what is there and
# press Apply. Then open each Tool step and pick its tool on your own connection to the simulated %s: the step's
# title and its arguments are already set. Check the arguments after you pick a tool, since the builder may reset them.
""" + APPROVE_NOTE

# What each pack differs in. A pack not named here takes DEFAULT.
DEFAULT = {
    "system": "company",          # what the header calls the system the tools connect to
    "hand_written": set(),        # agents whose canvas is not written by this tool
    "stop_at_approve": False,     # True: the canvas ends before an Approve step
    "first_field_only": False,    # True: the Request step asks for the form's first field only, required unless the form says not
    "field_beside_message": False,  # True: the form's field is pasted beside $trigger.message in a first Code step
    "bodies": False,              # True: a save's "body" is written out field by field from the operator's OpenAPI
    "strict": True,               # True: a fault in any agent writes nothing of the pack
    "left_out": {},               # agents a canvas cannot be written for from the folder, and what is missing
    "spec": None,                 # a folder of <agent>.yaml step specs that give each step's id, tool, connection and
                                  # arguments exactly, where the README's table gives them in words
    "header": None,
    "request_title": "Request",   # the title of the first step, which the run form shows
    "result_title": "Result",     # the title of the last step, which the run form shows as what you get
    "agent_specs": None,          # a folder of <agent>.yaml step specs whose agent nodes give each Agent step's message,
                                  # its display name and its timeout; read only for the Agent steps
    "label_with": None,           # the words a Request field's label is joined to its example or its choices with:
                                  # {"example": "...%s...", "choices": "...%s...", "between": "..."}; None: by the label
}
AGENT_ID = "PICK-YOUR-PUBLISHED-AGENT"   # the id of the published chat agent, set on your own cluster
PACKS = {
    "telecom": {"system": "operator", "hand_written": set(), "stop_at_approve": True,
                "first_field_only": True, "field_beside_message": True, "bodies": True, "strict": False,
                "header": TELECOM_HEADER},
    "insurance": {"system": "insurer", "left_out": {
        "investigation-case-file": "its workflow.yaml is missing, so there is no form for the Request step, and its "
                                   "step 4 is a step of the kind Agent that calls the published chat agent",
    }},
    "banking": {"system": "bank", "spec": "demo-bank/tools/workflows"},
    "manufacturing": {"system": "manufacturer"},
    "education": {"system": "university", "agent_specs": "demo-university/tools/workflows"},
    "government": {"agent_specs": "demo-municipality/tools/workflows"},
    "healthcare": {"agent_specs": "demo-health/tools/workflows"},
    "china": {"spec": "demo-china-company/tools/workflows", "request_title": "请求", "result_title": "结果"},
    "taiwan": {"spec": "demo-taiwan-company/tools/workflows", "request_title": "請求", "result_title": "結果"},
    "japan": {"spec": "demo-japan-company/tools/workflows", "request_title": "依頼", "result_title": "結果",
              "label_with": {"example": "（例：%s）", "choices": "（%s）", "between": "、"}},
    "saudi": {"spec": "demo-saudi-company/tools/workflows", "request_title": "الطلب", "result_title": "النتيجة",
              "label_with": {"example": " (مثال: %s)", "choices": " (%s)", "between": "، "}},
}


# The packs whose canvases this tool writes, and the packs whose canvases something else writes. A pack with a canvas
# file must be in one of the two: the test of every pack's canvases holds the first to this tool.
def generated_packs():
    """The packs tools/pack_generator writes. Each names itself in tools/pack.yaml of its service, so a new one is
    written here without a change to this file."""
    return sorted(yaml.safe_load(p.read_text(encoding="utf-8"))["pack"] for p in REPO.glob("*/tools/pack.yaml"))


WRITTEN_HERE = ["telecom", "procurement", "customer-service", "legal", "sales", "insurance", "government", "retail", "logistics", "banking", "hr", "finance", "healthcare", "manufacturing", "energy", "aviation", "education", "china", "taiwan", "japan", "saudi"] + generated_packs()
WRITTEN_ELSEWHERE = {
    "utilities": "demo-utility/tools/make_workflow_files.py, from demo-utility/tools/workflows/<agent>.yaml",
}


def settings(pack):
    out = dict(DEFAULT, **PACKS.get(pack, {}))
    if out["header"] is None:
        out["header"] = HEADER % out["system"]
    return out


def agents_folder(pack):
    return REPO / pack / "agents"


def workflow_agents(pack):
    """Every agent of the pack with a workflow/ folder, whether or not its canvas is written by this tool."""
    return sorted(p.parent.name for p in agents_folder(pack).glob("*/workflow") if p.is_dir())


def agents_with_steps(pack):
    conf = settings(pack)
    return [a for a in workflow_agents(pack) if a not in conf["hand_written"] and a not in conf["left_out"]]


def body_fields():
    """operationId -> the fields of its request body, from the simulated operator's own OpenAPI documents."""
    root = REPO / "demo-operator"
    for path in (root, root / "tests"):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    from fastapi.testclient import TestClient
    from conftest import ALL_SYSTEMS, make_env
    from operator_demo.app import create_app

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


def bodies_for(pack):
    return body_fields() if settings(pack)["bodies"] else {}


def slug(title):
    return "n_" + re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def step_rows(readme):
    """The rows of the README's first step table. A folder that holds two workflows gives two tables: the first is the
    workflow of workflow.yaml, and a row whose number does not follow on starts the second."""
    rows = []
    for line in readme.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[0].isdigit():
            if rows and int(cells[0]) <= rows[-1]["n"]:
                break
            rows.append({"n": int(cells[0]), "title": cells[1], "kind": cells[2].lower(), "uses": cells[3]})
    return rows


def with_loop_bodies(rows, readme):
    """The rows, with the body of each Loop step after it. The README gives a body in a row numbered after its Loop
    with an "a" ("| 7a | Read the rows of a store | Tool, the body of the Loop | ..."). A body row's number is the
    Loop's plus a half, and it carries body_of, the Loop's number."""
    bodies = {}
    for line in readme.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        found = re.fullmatch(r"(\d+)a", cells[0]) if len(cells) >= 4 else None
        if found and "body of the loop" in cells[2].lower():
            n = int(found.group(1))
            bodies[n] = {"n": n + 0.5, "title": cells[1], "kind": cells[2].split(",")[0].strip().lower(), "uses": cells[3],
                         "body_of": n}
    out = []
    for row in rows:
        out.append(row)
        if row["kind"] == "loop" and row["n"] in bodies:
            out.append(bodies[row["n"]])
    return out


def prompts(readme):
    part = readme.split("## The model's prompt", 1)
    return re.findall(r"```text\n(.*?)\n```", part[1].split("\n## ", 1)[0], re.S) if len(part) == 2 else []


def field_label(field, words=None):
    """The label the Request step shows. A label written in Chinese is joined to its choices or its example in Chinese.
    A pack that names its own words (label_with) joins every label with them: 契約書番号（例：MNC-3101）."""
    if words:
        if field.get("choices"):
            return field["label"] + words["choices"] % words["between"].join(field["choices"])
        return field["label"] + words["example"] % field.get("example", "")
    chinese = bool(re.search(r"[\u4e00-\u9fff]", field["label"]))
    if field.get("choices"):
        return field["label"] + ("：" + "、".join(field["choices"]) if chinese else ": " + ", ".join(field["choices"]))
    return field["label"] + ("，例如 " if chinese else ", for example ") + str(field.get("example", ""))


def form_fields(flow):
    """The form of workflow.yaml. A field written {label: a, b} in YAML is read as two keys: name it, do not guess."""
    fields = flow.get("form") or []
    for field in fields:
        extra = set(field) - {"id", "label", "kind", "required", "example", "choices"}
        if extra:
            raise ValueError("workflow.yaml: the form field %r has keys %s: quote its label" % (field.get("id"), sorted(extra)))
    return fields


def code_source(pack, text, fields):
    """The text of a Code step as the canvas holds it: the code file, and for telecom the form's field beside the message.

    A field the form marks not required is not put beside the message: a run that leaves it empty has no such field,
    and a step that names it cannot start. A filled field is in the message itself, which the step reads."""
    if (settings(pack)["field_beside_message"] and fields[0].get("required", True)
            and "r'''$trigger.message'''" in text):
        return text.replace("r'''$trigger.message'''", "r'''$trigger.message $trigger.%s'''" % fields[0]["id"])
    return text


def build(pack, agent, bodies):
    """The canvas of one agent and the notes on what it could not write. With a strict pack every note is a fault."""
    conf = settings(pack)
    folder = agents_folder(pack) / agent
    readme = (folder / "workflow" / "README.md").read_text(encoding="utf-8")
    flow = yaml.safe_load((folder / "workflow.yaml").read_text(encoding="utf-8"))
    fields = form_fields(flow)
    rows, notes = step_rows(readme), []
    if not conf["stop_at_approve"]:
        rows = with_loop_bodies(rows, readme)
    if conf["spec"]:  # the spec's nodes are the table's middle rows, in order and with the same titles
        spec = yaml.safe_load((REPO / conf["spec"] / f"{agent}.yaml").read_text(encoding="utf-8"))
        middle = [r for r in rows if r["kind"] not in ("request", "output")]
        if [r["title"] for r in middle] != [n["title"] for n in spec["nodes"]]:
            notes.append(f"the steps of {conf['spec']}/{agent}.yaml are not the rows of the table")
        else:
            for row, node in zip(middle, spec["nodes"]):
                row["spec"] = dict(node, connection=node.get("connection") or spec.get("connection"))
    code_text = {p.name: p.read_text(encoding="utf-8") for p in sorted((folder / "workflow").glob("code-step-*.py.txt"))}
    named = [re.search(r"`(code-step-[^`]+\.py\.txt)`", r["uses"]) for r in rows if r["kind"] == "code"]
    if conf["stop_at_approve"]:
        sources = code_text  # telecom: every code file of the folder
    else:
        sources = {m.group(1): code_text[m.group(1)] for m in named if m and m.group(1) in code_text}
    wanted = []  # the step names the code files use, in order of first use
    for text in sources.values():
        for name in re.findall(r"(?:\{\{|\$)(n_[a-z_]+)", text):
            if name not in wanted:
                wanted.append(name)

    ids, used = {}, set()
    if conf["stop_at_approve"] and not model_led(folder):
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
            found = re.search(r"`([a-z_]+)`", row["uses"])
            if not found:
                notes.append(f"step {row['n']} ({row['title']}): the table names no tool")
                row["tool"] = "unnamed"
            else:
                row["tool"] = found.group(1)
            ids[row["n"]] = "n_" + row["tool"]
            if row.get("spec"):  # the spec names the tool exactly where the table says "the same, with ..."
                row["tool"] = row["spec"].get("tool") or (row["tool"] if found else row["spec"]["id"][2:])
            if row.get("body_of") and ids[row["n"]] in used:  # a Loop's body reads a tool read before it: name it by its title
                ids[row["n"]] = slug(row["title"])
        else:
            ids[row["n"]] = slug(row["title"])
        if row.get("spec"):  # the spec's id is the name the code files use for the step
            ids[row["n"]] = row["spec"]["id"]
        used.add(ids[row["n"]])

    # a model step is named by the code that reads its answer, which may be shorter than its title
    spare = [w for w in wanted if w not in used]
    if conf["stop_at_approve"]:  # telecom: a spare name goes to a tool read more than once, then to a model step
        for row in rows:
            if row["kind"] == "tool" and ids[row["n"]] not in wanted and spare:  # one tool read more than once
                ids[row["n"]] = spare.pop(0)
        for row in rows:
            if row["kind"] == "llm" and ids[row["n"]] not in wanted and spare:
                ids[row["n"]] = spare.pop(0)
    else:
        # the code reads a Tool step's output as {{n_...}} and a Code or model step's as $n_...: a name the table does
        # not give goes, in order of first use, to the first step of that sort whose own name no code file reads
        alltext = "\n".join(sources.values())
        as_tool = [w for w in spare if "{{" + w + "}}" in alltext]
        as_step = [w for w in spare if w not in as_tool]
        seen = set()
        for row in rows:  # a tool read a second time does not own the name its first read has
            row["free"] = ids[row["n"]] not in wanted or ids[row["n"]] in seen
            seen.add(ids[row["n"]])
        for row in rows:  # first a name that begins the step's own title ("Read the report" for "Read the report for its facts")
            for names in (as_tool, as_step):
                for name in list(names):
                    if row["free"] and row["kind"] in ("tool", "code", "llm", "agent") \
                            and (slug(row["title"]) + "_").startswith(name + "_") and (names is as_tool) == (row["kind"] == "tool"):
                        ids[row["n"]] = name
                        names.remove(name)
                        row["free"] = False
        for sort, names in (({"tool"}, as_tool), ({"llm", "agent"}, as_step), ({"code"}, as_step)):
            for row in rows:
                if row["kind"] in sort and row["free"] and names:
                    ids[row["n"]] = names.pop(0)
                    row["free"] = False

    def refs(text):
        return re.sub(r"\$<step (\d+)>", lambda m: "$" + ids[int(m.group(1))] if int(m.group(1)) in ids else m.group(0), text)

    def result_of(row):
        found = re.search(r"`(\$(?:<step \d+>|n_[a-z_]+)\.result)`", row["uses"])
        if found and not conf["stop_at_approve"]:
            return refs(found.group(1))
        last_code = [r for r in rows if r["kind"] == "code"][-1]
        return "$%s.result" % ids[last_code["n"]]

    def shows(row):
        """What an Approve step shows the person: the step its table row names ("the reply of step 6"), else the Result."""
        found = re.search(r"\b(?:result|reply|output) of step (\d+)", row["uses"])
        if found and int(found.group(1)) in ids:
            return "$%s.result" % ids[int(found.group(1))]
        return result_of(output[0]) if output else ""

    specs_of_agents = None
    if conf["agent_specs"] or conf["spec"]:  # a pack's spec of every step gives its agent nodes too
        spec_path = REPO / (conf["agent_specs"] or conf["spec"]) / f"{agent}.yaml"
        if spec_path.is_file():
            specs_of_agents = {n["title"]: n for n in yaml.safe_load(spec_path.read_text(encoding="utf-8"))["nodes"]
                               if n.get("kind") == "agent"}

    def agent_node(row):
        """The config of an Agent step: the message it is handed, the name shown on the step, the timeout and a
        placeholder for the published agent's id. None, with a note, when the table and the spec do not give them."""
        said = re.search(r"message `([^`]+)`", row["uses"])
        message = refs(said.group(1)) if said else None
        timeout = re.search(r"timeout (\d+) seconds", row["uses"])
        seconds, name = (int(timeout.group(1)) if timeout else None), row["title"]
        if specs_of_agents is not None:
            spec_node = specs_of_agents.get(row["title"])
            if spec_node is None:
                notes.append(f"step {row['n']} ({row['title']}): the spec has no agent node of that title")
                return None
            if message is not None and message != spec_node["message"]:
                notes.append(f"step {row['n']} ({row['title']}): the table and the spec give different messages")
                return None
            message = spec_node["message"]
            seconds = spec_node.get("timeout_s") or seconds
            name = spec_node.get("display_name") or name
        if not message:
            notes.append(f"step {row['n']} ({row['title']}): the table gives the Agent step no message")
            return None
        config = {"agent_id": AGENT_ID, "message": message, "display_name": name, "agent_type": "chat"}
        if seconds:
            config["timeout_s"] = int(seconds)
        return config

    the_prompts, nodes, done_args = prompts(readme), [], {}
    output = [r for r in rows if r["kind"] == "output"]
    for row in rows:
        node = {"id": ids[row["n"]], "title": row["title"]}
        if row["kind"] == "request":
            asked = fields[:1] if conf["first_field_only"] else fields
            node.update(kind="in", title=conf["request_title"], config={"inputs": [
                {"id": f["id"], "type": "text", "label": field_label(f, conf["label_with"]),
                 "required": bool(f.get("required", conf["first_field_only"]))} for f in asked]})
        elif row["kind"] == "output":
            node.update(kind="out", title=conf["result_title"], config={"shape": result_of(row), "sideEffect": "none"})
        elif row["kind"] == "code":
            found = re.search(r"`(code-step-[^`]+\.py\.txt)`", row["uses"])
            if not found or found.group(1) not in code_text:
                notes.append(f"step {row['n']} ({row['title']}): the table names no code file of the folder")
                continue
            node.update(kind="code", config={"language": "python", "code": code_source(pack, code_text[found.group(1)], fields)})
        elif row["kind"] == "llm":
            if not the_prompts:
                notes.append(f"step {row['n']} has no prompt in the README")
            tier = re.search(r"\b([A-Za-z]+) tier\b", row["uses"])
            node.update(kind="llm", config={"tier": tier.group(1).lower() if tier and not conf["stop_at_approve"] else "reasoning",
                                            "temperature": 0, "prompt": refs(the_prompts.pop(0)) if the_prompts else ""})
        elif row["kind"] == "agent":
            given = agent_node(row)
            if given is None:
                continue
            node.update(kind="agent", config=given)
            node["sub"] = given["display_name"]
        elif row["kind"] == "tool":
            found = re.search(r"arguments `(\{.*?\})`", row["uses"])
            whole = re.search(r"arguments `(\$<step \d+>\.json)` as the whole arguments", row["uses"])
            args = {}
            same = re.search(r"the same arguments as step (\d+)", row["uses"])
            if same and int(same.group(1)) in done_args:  # the table gives the arguments of an earlier Tool step
                args = json.loads(done_args[int(same.group(1))])
            elif re.search(r"\bno arguments\b", row["uses"]) and not found:
                pass  # the table says the tool takes none
            elif found:
                try:
                    args = json.loads(refs(found.group(1)))
                except ValueError:
                    notes.append(f"step {row['n']} ({row['tool']}): its arguments are not JSON: {found.group(1)}")
            elif row.get("spec") and "args" in row["spec"]:  # the table gives them in words; the spec exactly
                args = dict(row["spec"]["args"] or {})
            elif not whole:
                notes.append(f"step {row['n']} ({row['tool']}): the table gives no arguments as JSON")
            if found and row.get("spec") and "args" in row["spec"] and args != dict(row["spec"]["args"] or {}):
                notes.append(f"step {row['n']} ({row['tool']}): the table and the spec give different arguments")
            if whole:  # one step's JSON is every argument: the builder takes them name by name
                if row["tool"] not in bodies:
                    notes.append(f"step {row['n']} ({row['tool']}): its arguments are one step's JSON and no field list is known")
                args = {f: f"{refs(whole.group(1))}.{f}" for f in bodies.get(row["tool"], [])}
            if isinstance(args.get("body"), str) and row["tool"] in bodies:
                source = args.pop("body")
                args.update({f: f"{source}.{f}" for f in bodies[row["tool"]]})
            elif "body" in args and conf["bodies"]:  # elsewhere a body is kept as the table gives it
                notes.append(f"step {row['n']} ({row['tool']}): its body is not one step's JSON; set its arguments in the builder")
            if "$<step" in json.dumps(args):
                notes.append(f"step {row['n']} ({row['tool']}): its arguments name a step the canvas does not have")
            node.update(kind="tool", config={"args": json.dumps(args)})
            done_args[row["n"]] = node["config"]["args"]
            if not conf["stop_at_approve"]:  # the tool to pick, and on which connection, as the table names them
                connection = re.search(r"`%s` \(([^)]*)\)" % row["tool"], row["uses"])
                connection = connection.group(1) if connection else None
                if row.get("spec") and row["spec"].get("connection"):
                    named = row["spec"]["connection"] + " connection"
                    if connection and connection != named:
                        notes.append(f"step {row['n']} ({row['tool']}): the table names the {connection}, the spec the {named}")
                    connection = connection or named
                node["sub"] = row["tool"] + (" (%s)" % connection if connection else "")
        elif row["kind"] == "loop":
            # the builder's Loop: config loop_kind (map runs the passes side by side, for_each one after another),
            # iterate_over, max_iterations and concurrency; its body is the step on the path that leaves it and comes back
            over = re.search(r'Iterate over"? `([^`]+)`', row["uses"])
            how = re.search(r'Loop kind "([A-Za-z ]+)"', row["uses"])
            loop_kind = {"parallel": "map", "sequential": "for_each"}.get(how.group(1).lower()) if how else None
            most = re.search(r'"Max iter" (\d+)', row["uses"])
            limit = re.search(r"parallel limit (\d+)", row["uses"])
            if not over or not loop_kind or not any(r.get("body_of") == row["n"] for r in rows):
                notes.append(f"step {row['n']} ({row['title']}): the table does not give the Loop's kind, its list and its body")
                continue
            node.update(kind="loop", config={"loop_kind": loop_kind, "iterate_over": refs(over.group(1)),
                                             "max_iterations": int(most.group(1)) if most else 50,
                                             "concurrency": int(limit.group(1)) if limit else 4})
        elif row["kind"] in ("http", "compare_last"):
            # the builder's HTTP step takes method, url and timeout_seconds; compare_last takes key and value
            keys = ("method", "url", "timeout_seconds") if row["kind"] == "http" else ("key", "value")
            given = row.get("spec") or {}
            if not all(k in given for k in keys):
                notes.append(f"step {row['n']} ({row['title']}): no spec gives the {row['kind']} step's {', '.join(keys)}")
                continue
            node.update(kind=row["kind"], config={k: given[k] for k in keys})
        elif row["kind"] in ("approve", "approval"):
            node.update(kind="approve", config={"set_by_hand": row["uses"],
                                                "shows": shows(row)})
        else:
            notes.append(f"step {row['n']}: a step of the kind {row['kind']!r} is not written; add it in the builder")
            continue
        if row.get("body_of"):
            node["body_of"] = ids[row["body_of"]]
        nodes.append(node)

    have = [n["id"] for n in nodes]
    missing = [w for w in wanted if w not in have]
    if missing:
        notes.append("the code files use step names the canvas does not have: " + ", ".join(missing))
    if not conf["stop_at_approve"]:
        if len(have) != len(set(have)):
            notes.append("two steps share a name: " + ", ".join(sorted({i for i in have if have.count(i) > 1})))
        if [n["kind"] for n in nodes].count("in") != 1 or [n["kind"] for n in nodes].count("out") != 1:
            notes.append("the table does not give one Request step and one Result step")
    main = [n for n in nodes if "body_of" not in n]
    at = {}
    for i, node in enumerate(main):
        at[node["id"]] = 120 + 260 * i
    for node in nodes:  # a Loop's body sits under its Loop
        body_of = node.pop("body_of", None)
        node.update(position={"x": at[body_of] if body_of else at[node["id"]], "y": 400 if body_of else 240}, width=None,
                    sub=node.pop("sub", ""), badge=None)
        if body_of:
            node["_loop"] = body_of
    pairs = list(zip(main, main[1:]))
    for node in nodes:  # the body's path: out of the Loop, through the body, back to the Loop
        if "_loop" in node:
            loop = node.pop("_loop")
            pairs += [({"id": loop}, node), (node, {"id": loop})]
    edges = [{"id": f"e{i + 1}", "source": a["id"], "target": b["id"], "source_handle": "right", "target_handle": "left",
              "label": None, "animated": False, "condition": None} for i, (a, b) in enumerate(pairs)]
    height = 620 if len(main) < len(nodes) else 460
    canvas = {"type": "workflow_dag", "version": 1, "canvas": {"width": 380 + 260 * len(main), "height": height}, "nodes": nodes, "edges": edges}
    return canvas, notes


def model_led(folder):
    """True for a model-led agent: its agent.yaml names the model agents its graph hands part of the job to."""
    agent_file = folder / "agent.yaml"
    return agent_file.is_file() and bool((yaml.safe_load(agent_file.read_text(encoding="utf-8")) or {}).get("model_agents"))


def text_of(pack, canvas):
    """The canvas as its file holds it: the pack's header, with the note on Approve steps where the canvas has one and
    the header does not already say it, then the canvas."""
    header = settings(pack)["header"]
    if any(n.get("kind") == "approve" for n in canvas["nodes"]) and APPROVE_NOTE not in header:
        header += APPROVE_NOTE
    return header + yaml.safe_dump(canvas, sort_keys=False, allow_unicode=True, width=10000)


def main(argv):
    check = "--check" in argv
    names = [a for a in argv if not a.startswith("--")]
    if not names:
        print(__doc__)
        return 2
    pack, agents = names[0], names[1:]
    if not agents_folder(pack).is_dir():
        print(f"no pack {pack!r}: there is no folder {pack}/agents")
        return 2
    conf, bodies = settings(pack), bodies_for(pack)
    written, faults, differ = {}, {}, []
    for agent in agents or agents_with_steps(pack):
        try:
            canvas, notes = build(pack, agent, bodies)
        except (ValueError, KeyError, IndexError) as fault:
            canvas, notes = None, [str(fault)]
        if canvas is None or (notes and conf["strict"]):
            faults[agent] = notes
            continue
        written[agent] = (canvas, notes)
    for agent, notes in faults.items():
        print(f"{agent}: NOT WRITTEN" + "".join("\n    fault: " + n for n in notes))
    if faults and conf["strict"]:
        print(f"{pack}: nothing written, {len(faults)} agent(s) cannot be written from their folders")
        return 1
    for agent, (canvas, notes) in written.items():
        path = agents_folder(pack) / agent / "workflow.canvas.yaml"
        text = text_of(pack, canvas)
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                differ.append(agent)
            continue
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"{agent}: {len(canvas['nodes'])} steps" + "".join("\n    note: " + n for n in notes))
    if check:
        print(f"{pack}: {len(written) - len(differ)} of {len(written)} canvases on file are what this writes"
              + "".join("\n    differs: " + a for a in differ))
        return 1 if differ else 0
    print(f"{pack}: {len(written)} canvases written")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
