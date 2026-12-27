"""README.md counts and names the operations as the OpenAPI documents serve them."""
import re
from pathlib import Path

from conftest import ALL_SYSTEMS, H

PAGE = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")


def served(client) -> dict:
    """system -> kind of effect -> the operation ids."""
    out = {}
    for system in ALL_SYSTEMS:
        kinds = out[system] = {"read": [], "draft": [], "change": []}
        for item in client.get(f"/{system}/openapi.json").json()["paths"].values():
            for op in item.values():
                kinds[op["x-effect"]].append(op["operationId"])
    return out


def test_the_counts_of_the_page_are_those_of_the_documents(client):
    total = {"read": 0, "draft": 0, "change": 0}
    for system, kinds in served(client).items():
        n = {k: len(v) for k, v in kinds.items()}
        total = {k: total[k] + n[k] for k in total}
        row = next(line for line in PAGE.splitlines() if f"| /{system} |" in line)
        said = f"{sum(n.values())}，均只读" if not n["draft"] + n["change"] else \
            f"{sum(n.values())}：{n['read']} 个只读，{n['draft']} 个保存草稿，{n['change']} 个变更"
        assert row.rstrip(" |").endswith(said), (system, said, row)
    assert (f"共{sum(total.values())}个操作：{total['read']}个只读，{total['draft']}个保存草稿，{total['change']}个变更") in PAGE


def test_every_change_and_every_arrival_is_on_the_page(client):
    named = set(re.findall(r"^\| [^|]+ \| `([a-z_]+)` \|", PAGE, re.MULTILINE))
    assert named == {op for kinds in served(client).values() for op in kinds["change"]}
    detail = client.post("/admin/simulate/no-such-kind", headers=H).json()["detail"]
    on_page = set(re.findall(r"POST /admin/simulate/([a-z-]+)`", PAGE))
    assert len(on_page) == 12 and all(kind in detail for kind in on_page), detail
