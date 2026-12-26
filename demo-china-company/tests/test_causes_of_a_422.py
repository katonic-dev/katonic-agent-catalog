"""The sentence of an operation that names when it answers 422, compared with what makes it do so. The wrong bodies are
written from the fields of each operation that is not a read, so a field with a limit its sentence leaves out fails here."""
import copy
import json
import re
from pathlib import Path

import test_finance
import test_legal
import test_marketing
import test_office
import test_procurement
import test_service
from change_helpers import held, made
from conftest import H
from test_changes_shared import operations

BY, VERSION = "LCE-1101", 1
FINDING = {"record": "x", "quote": "x", "mark": "无需提示", "finding": "x"}
QUESTION = {"rule": "ZBR-5", "quote": "投标总价", "asks_for": "说明投标文件原文", "question": "请说明。"}
LINE = {"point": "HTC-2", "stance": "接受"}
REPLY = {"review_version": VERSION, "lines": [LINE], "cover": "您好。"}
REPAIR = {"decided_by": BY, "ask": "维修", "outcome": "同意", "review_version": VERSION, "cost_bearer": "公司承担",
          "engineer_finding": "非人为损坏"}
RETURN = {"decided_by": BY, "ask": "退货", "outcome": "同意", "review_version": VERSION, "unused_confirmed": True}
PAY = {"decided_by": BY, "ask": "赔偿", "outcome": "同意", "review_version": VERSION, "amount": 10.5}
REJECT = {"decided_by": BY, "outcome": "否决投标", "review_version": VERSION, "grounds": ["ZBR-1"]}
AWARD = {"decided_by": BY, "outcome": "定标", "bid_id": "LCB-6201"}

# Bodies each operation takes; together they hold every field it has, but for the texts that may be left out.
GOOD = {
    **{name: [{**module.good_body(), "findings": [FINDING]}] for name, module in {
        "save_expense_claim_review": test_finance, "save_contract_review": test_legal, "save_copy_review": test_marketing,
        "save_document_check": test_office, "save_bid_review": test_procurement, "save_ticket_review": test_service}.items()},
    "save_contract_reply": [REPLY],
    "send_contract_reply": [{"reply_version": VERSION, "sent_by": BY}],
    "decide_expense_claim": [{"decided_by": BY, "outcome": "批准", "review_version": VERSION}],
    "post_expense_voucher": [{"posted_by": BY}],
    "sign_document": [{"signed_by": BY, "check_version": VERSION}],
    "register_issued_document": [{"registered_by": BY}],
    "decide_copy_draft": [{"decided_by": BY, "outcome": "审核通过", "review_version": VERSION}],
    "schedule_copy_release": [{"scheduled_by": BY, "release_on": "2026-12-02"}],
    "save_bid_clarification": [{"review_version": VERSION, "questions": [QUESTION]}],
    "send_bid_clarification": [{"clarification_version": VERSION, "sent_by": BY}],
    "decide_bid": [REJECT],
    "decide_tender": [AWARD],
    "decide_ticket_request": [REPAIR, RETURN, PAY],
    "send_ticket_reply": [{"review_version": VERSION, "sent_by": BY, "clock": "10:30"}],
}
# What a body needs besides the limits of its single fields: (operation, the body, the cause its sentence names).
TOGETHER = [
    *(("save_expense_claim_review", {**test_finance.good_body(), "findings": [{**FINDING, "line": line}]},
       "发现的 line 既不是行号也不是空值") for line in ("第1行", 0, 101, 1.5, True)),
    ("save_contract_reply", {**REPLY, "lines": [{**LINE, "stance": "另拟文字"}]}, "选“另拟文字”而没有写文字"),
    ("save_contract_reply", {**REPLY, "lines": [{**LINE, "wording": "x"}]}, "选其他意见而写了文字"),
    ("schedule_copy_release", {"scheduled_by": BY, "release_on": "2026/12/02"}, "日期不是 YYYY-MM-DD"),
    ("schedule_copy_release", {"scheduled_by": BY, "release_on": "2026-12-02T10:00"}, "带有时间"),
    ("schedule_copy_release", {"scheduled_by": BY, "release_on": "2026-02-30"}, "日历中没有这一天"),
    ("save_bid_clarification", {"review_version": VERSION, "questions": [{**QUESTION, "quote": "投标"}]}, "引文少于4个字"),
    ("decide_bid", {**REJECT, "grounds": []}, "否决投标没有写依据"),
    ("decide_bid", {**REJECT, "outcome": "通过审查"}, "通过审查写了依据"),
    ("decide_tender", {**AWARD, "bid_id": None}, "定标没有写投标文件"),
    ("decide_tender", {**AWARD, "outcome": "终止招标", "note": "x"}, "终止招标写了投标文件"),
    ("decide_tender", {"decided_by": BY, "outcome": "终止招标"}, "没有写理由"),
    ("decide_ticket_request", {**REPAIR, "cost_bearer": None}, "同意维修没有写费用承担方"),
    ("decide_ticket_request", {**PAY, "amount": None}, "同意赔偿没有写金额"),
    ("decide_ticket_request", {**PAY, "amount": 10.555}, "超过两位小数"),
    ("decide_ticket_request", {**PAY, "amount": True}, "字段类型不符"),
    ("decide_ticket_request", {**REPAIR, "outcome": "不同意"}, "写了与所处理的诉求或结果无关的字段"),
    ("decide_ticket_request", {**PAY, "outcome": "不同意"}, "写了与所处理的诉求或结果无关的字段"),
    ("decide_ticket_request", {**PAY, "unused_confirmed": True}, "写了与所处理的诉求或结果无关的字段"),
    ("decide_ticket_request", {**PAY, "engineer_finding": "人为损坏"}, "写了与所处理的诉求或结果无关的字段"),
]
# The words for a limit of one field, where they are not the general ones of words_for.
WORDS = {
    ("mark", "choice"): "标记或提议不在上述用语之内", ("proposal", "choice"): "标记或提议不在上述用语之内",
    ("rows", "few"): "一行也没有发送",
    ("stance", "choice"): "意见不在上述用语之内", ("lines", "many"): "要点多于40行",
    ("point", "blank"): "要点为空白", ("point", "long"): "要点为空白或超过40个字", ("cover", "blank"): "回复正文为空白",
    ("questions", "few"): "没有写问题", ("questions", "many"): "问题超过40个",
    ("rule", "choice"): "条目不是 ZBR-1 至 ZBR-8 或“无”", ("asks_for", "choice"): "请求事项不在上述用语之内",
    ("grounds", "choice"): "所列依据不是 ZBR-1 至 ZBR-8 或 ZBL-1", ("grounds", "many"): "所列依据超过9条",
    ("ask", "choice"): "诉求、处理结果、费用承担方或工程师的认定不在规定用语之内",
    ("cost_bearer", "choice"): "费用承担方或工程师的认定不在规定用语之内",
    ("engineer_finding", "choice"): "工程师的认定不在规定用语之内",
    ("amount", "small"): "金额不大于零", ("amount", "large"): "过大", ("clock", "form"): "clock 不是24小时制的时间",
}


def words_for(field: str, kind: str) -> tuple:
    """The words of the cause, any one of which will do."""
    if (field, kind) in WORDS:
        return (WORDS[field, kind],)
    if field.endswith("_by"):
        return {"blank": ("员工编号为空白",), "long": ("员工编号为空白或超过40个字",)}[kind]
    if field.endswith("_version"):
        return {"small": ("版本号不是正整数",), "large": ("大于100000",)}[kind]
    if field == "outcome":
        return ("决定不在上述用语之内", "结论不在上述用语之内", "处理结果、费用承担方或工程师的认定不在规定用语之内")
    assert kind == "blank", f"no words are written here for {field}: {kind}"
    return ("必填字段为空白",)


def limits(name: str, schema: dict, value):
    """(kind, a value outside it) for each limit the document gives for one field."""
    if "enum" in schema:
        yield "choice", "没有这一项"
    if schema.get("minLength"):
        yield "blank", "\u3000"
    if "maxLength" in schema:
        yield "long", "x" * (schema["maxLength"] + 1)
    if "pattern" in schema:
        yield "form", "没有这一项"
    if "minimum" in schema:
        yield "small", schema["minimum"] - (0 if schema.get("exclusiveMinimum") else 1)
    if "maximum" in schema:
        yield "large", schema["maximum"] + 1
    if schema.get("minItems"):
        yield "few", []
    if "maxItems" in schema:
        yield "many", [value[0]] * (schema["maxItems"] + 1)


def wrong(schema: dict, doc: dict, body: dict):
    """(the wrong body, the field, the words one of which names the cause) for every way one field can be wrong."""
    def form(s):
        return doc["components"]["schemas"][s["$ref"].split("/")[-1]] if "$ref" in s else s

    schema = form(schema)
    for name in schema.get("required", []):
        yield {k: v for k, v in body.items() if k != name}, name, ("缺少必填字段",)
    for name, field in schema["properties"].items():
        yield {**body, name: {"x": {}}}, name, ("字段类型不符",)
        if name not in body:
            continue
        for kind, value in limits(name, field, body[name]):
            yield {**body, name: value}, name, words_for(name, kind)
        if name.endswith("_version"):
            for value in (0, -1, 1.5, True):
                yield {**body, name: value}, name, ("版本号不是正整数",)
        if field.get("type") == "string" and "enum" not in field:
            yield {**body, name: "\ud83d"}, name, ("无法识别的字符",)
        if field.get("type") == "array":
            inner = form(field["items"])
            if "properties" in inner:
                for part, at, words in wrong(inner, doc, body[name][0]):
                    yield {**body, name: [part]}, at, words
            else:
                for kind, value in limits(name, inner, None):
                    yield {**body, name: [value]}, name, words_for(name, kind)


def test_the_422_sentence_of_every_operation_that_is_not_a_read_names_every_cause(client, store):
    before, seen, left_out, answers = held(store), set(), [], []

    def send(path, body):
        r = client.post(path, content=json.dumps(body), headers={**H, "Content-Type": "application/json"})
        answers.append(r.json()["detail"])
        return r

    for system, path, op, doc in operations(client):
        if op["x-effect"] == "read":
            continue
        name = op["operationId"]
        seen.add(name)
        path = f"/{system}" + re.sub(r"\{[^}]*\}", "ZZZ-0", path)
        sentence = "".join(s for s in op["description"].split("。") if "422" in s)
        schema = op["requestBody"]["content"]["application/json"]["schema"]
        cases = [(body, "", (words,)) for of, body, words in TOGETHER if of == name]
        for good in GOOD[name]:
            assert send(path, good).status_code == 404, (name, "a body the operation takes", answers[-1])
            cases += [({**copy.deepcopy(good), "no_such_field": 1}, "no_such_field", ("发送了其他字段",))]
            cases += list(wrong(schema, doc, good))
        for part in ("lines", "questions"):
            if part in GOOD[name][0]:
                good = GOOD[name][0]
                cases.append(({**good, part: [{**good[part][0], "no_such_field": 1}]}, "no_such_field", ("发送了其他字段",)))
        for body, field, words in cases:
            r = send(path, body)
            assert r.status_code == 422 and field in answers[-1], (name, field, words, r.text)
            if not any(w in sentence for w in words):
                left_out.append((name, field, words))
        fields = {k for good in GOOD[name] for k in good}
        known = doc["components"]["schemas"][schema["$ref"].split("/")[-1]]["properties"]
        assert set(known) - fields <= {"note", "drafted_by", "summary"}, f"{name}: GOOD holds every field with a limit"
    assert not left_out, sorted({(n, f, w[0]) for n, f, w in left_out})
    assert seen == set(GOOD) and held(store) == before

    # Every check written in a form is met above, so another one comes with its line in TOGETHER. A blank text never
    # reaches the check of its own: the form reads it as an empty one first.
    source = "".join(p.read_text(encoding="utf-8") for p in
                     (Path(__file__).resolve().parents[1] / "china_company" / "systems").glob("*.py"))
    said = "".join(answers)
    messages = [re.split(r"\{", m)[0] for m in re.findall(r'raise ValueError\(f?"([^"]+)"', source)]
    assert len(messages) == source.count("raise ValueError(") and not [m for m in messages if m not in said + "此字段不得为空白"]
    routes = [m for m in re.findall(r'HTTPException\(422, f?"([^"]*)"?', source) if "个编号" not in m]
    assert len(routes) == 1 and "不是 {b['id']} 的原文" in source


def test_a_quote_that_is_not_in_the_bid_is_a_cause_the_sentence_names(client):
    made(client, "/procurement/bids/LCB-6203/reviews", {**test_procurement.good_body(), "findings": []})
    body = {"review_version": 1, "questions": [{**QUESTION, "quote": "投标文件中没有的一句话"}]}
    r = client.post("/procurement/bids/LCB-6203/clarifications", json=body, headers=H)
    assert r.status_code == 422 and "不是 LCB-6203 的原文" in r.json()["detail"]
    said = {op["operationId"]: op["description"] for _, _, op, _ in operations(client)}
    assert "引文少于4个字或不是投标文件的原文" in said["save_bid_clarification"]
