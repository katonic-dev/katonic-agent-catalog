"""The Connect page: ready commands that join an agent to this company's systems.

Every system has its own MCP address. The page writes the commands for the systems picked and for what the agent
may do there, with this service's own address filled in, so nobody has to put an address together by hand. It
needs no key and never shows one: the file and the lines carry the placeholder YOUR_KEY. No client is named:
the file is the common mcpServers form, and the plain facts serve any other client.

Every line the page prints is tried in tests/test_connect_page.py, so the page cannot drift from the service.
"""

from __future__ import annotations

import html
import json

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse

from .common import public_scheme

PLACEHOLDER = "YOUR_KEY"
# What the page offers, and what each choice puts on the address. The first is the default: an agent joined from
# it cannot change anything in the company until someone picks the full address on purpose.
CHOICES = {"read,draft": "?effects=read,draft", "read": "?effects=read", "all": ""}

# The fonts a page asks for after the system's own. A language that is not named takes the Chinese ones.
CHINESE_FONTS = '"PingFang SC","Microsoft YaHei"'
FONTS = {"ja": '"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic UI","Yu Gothic",Meiryo'}

STYLE = (
    'body{font-family:system-ui,Segoe UI,' + CHINESE_FONTS + ',Arial,sans-serif;max-width:60rem;'
    "margin:2rem auto;padding:0 1rem;line-height:1.5;color:#1b2430}"
    "table{border-collapse:collapse;width:100%;margin:1rem 0}"
    "td,th{border:1px solid #c9d1dc;padding:6px 10px;text-align:left;vertical-align:top;font-size:.92rem}"
    "th{background:#eef2f7;width:17rem}code{background:#eef2f7;padding:1px 4px}"
    "code,pre{font-family:ui-monospace,SFMono-Regular,Consolas,Menlo,monospace}"
    "pre{background:#eef2f7;border:1px solid #c9d1dc;padding:10px 12px;font-size:.88rem;white-space:pre-wrap;"
    "overflow-wrap:anywhere}"
    "fieldset{border:1px solid #c9d1dc;margin:1rem 0;padding:.6rem 1rem}legend{font-weight:600;padding:0 .4rem}"
    "label{display:block;margin:.3rem 0}"
    ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(18rem,1fr));gap:0 1rem}"
    "button{font:inherit;padding:.45rem 1rem;border:1px solid #1b2430;background:#1b2430;color:#fff;cursor:pointer}"
)

TEXT = {
    "en": {
        "title": "Connect an agent to {name} (simulated)",
        "back": "Back to {name}",
        "intro": "Each system of the company has its own MCP address. Pick the systems the agent's job needs and "
                 "what the agent may do there, and this page writes a project file and the lines to check it, with "
                 "this service's address filled in.",
        "key": "Replace <code>YOUR_KEY</code> with the key this service was started with (the "
               "<code>{setting}</code> setting). The key is not shown here.",
        "no_key": "Sign-in is off on this service, so nothing here carries a key.",
        "pick": "1. Pick",
        "systems": "Systems",
        "may": "What the agent may do",
        "sep": ". ",
        "read,draft": "Read and save drafts",
        "read,draft_note": "The tool list holds only the tools that read or save a draft. Nothing in the company "
                           "changes.",
        "read": "Read only",
        "read_note": "The tool list holds only the tools that read.",
        "all": "Everything, including changes",
        "all_note": "For testing an agent that acts. Mark the run first and read what changed afterwards "
                    "(section 5).",
        "few": "Each system adds its tools to the agent's list, so connect only the systems the job needs.",
        "write": "Write the file and the lines",
        "check": "2. Check the address and the key",
        "check_note": "It answers with the company's date and a count of its records. An answer of 401 means the "
                      "key is wrong. In Windows PowerShell write <code>curl.exe</code>.",
        "check_note_off": "It answers with the company's date and a count of its records. In Windows PowerShell "
                          "write <code>curl.exe</code>.",
        "file": "3. A project file for an MCP client",
        "file_note": "MCP clients that read an <code>mcpServers</code> file take these entries as they are. If "
                     "your client reads <code>.mcp.json</code> in the project's folder, save them as that file; "
                     "if not, copy them into the client's own settings file. A client may ask you to approve "
                     "the servers the first time.",
        "other": "4. Any other MCP client",
        "transport": "Transport",
        "transport_v": "Streamable HTTP",
        "address": "Address",
        "sse": "Older transport (SSE)",
        "key_row": "Key",
        "key_v": "the header <code>X-API-Key</code>, or <code>Authorization: Bearer</code>",
        "key_off": "none: sign-in is off",
        "limit": "To limit what the agent may do",
        "limit_v": "add <code>?effects=read,draft</code> or <code>?effects=read</code> to the address",
        "openapi": "OpenAPI document, for a platform that imports OpenAPI",
        "see": "5. See what the agent did",
        "see_note": "Send the first line before the run and the other two after it. The second lists every field "
                    "the run changed, with the value before and after. The third lists every call the agent made "
                    "and how it was answered: <code>answered</code>, <code>refused</code> or <code>applied</code>.",
    },
    "zh-CN": {
        "title": "将智能体连接到{name}（模拟）",
        "back": "返回{name}",
        "intro": "公司的每个系统都有自己的 MCP 地址。选择智能体的工作需要的系统，以及智能体在其中可以做什么，"
                 "本页就会写出已填好本服务地址的项目文件和检查用的命令。",
        "key": "把 <code>YOUR_KEY</code> 换成启动本服务时设置的密钥（<code>{setting}</code> 设置）。此页不显示密钥。",
        "no_key": "本服务已关闭密钥校验，所以这里的内容都不带密钥。",
        "pick": "1. 选择",
        "systems": "系统",
        "may": "智能体可以做什么",
        "sep": "。",
        "read,draft": "读取和保存草稿",
        "read,draft_note": "工具列表只包含读取或保存草稿的工具。公司的数据不会被修改。",
        "read": "只读取",
        "read_note": "工具列表只包含读取的工具。",
        "all": "全部，包括修改",
        "all_note": "用于测试会执行操作的智能体。先标记运行起点，运行后再查看改动（见第 5 节）。",
        "few": "每个系统都会把自己的工具加入智能体的工具列表，所以只连接工作需要的系统。",
        "write": "写出文件和命令",
        "check": "2. 检查地址和密钥",
        "check_note": "它会返回公司日期和各类记录的数量。返回 401 表示密钥不对。在 Windows PowerShell 中请写 "
                      "<code>curl.exe</code>。",
        "check_note_off": "它会返回公司日期和各类记录的数量。在 Windows PowerShell 中请写 <code>curl.exe</code>。",
        "file": "3. 供 MCP 客户端使用的项目文件",
        "file_note": "读取 <code>mcpServers</code> 文件的 MCP 客户端可以直接使用这些条目。如果你的客户端读取项目文件夹中的 "
                     "<code>.mcp.json</code>，就把它们保存为该文件；否则复制到客户端自己的设置文件中。"
                     "第一次使用时，客户端可能会请你确认其中的服务。",
        "other": "4. 其他 MCP 客户端",
        "transport": "传输方式",
        "transport_v": "Streamable HTTP",
        "address": "地址",
        "sse": "旧的传输方式（SSE）",
        "key_row": "密钥",
        "key_v": "请求头 <code>X-API-Key</code>，或 <code>Authorization: Bearer</code>",
        "key_off": "不需要：密钥校验已关闭",
        "limit": "限制智能体可以做什么",
        "limit_v": "在地址后加上 <code>?effects=read,draft</code> 或 <code>?effects=read</code>",
        "openapi": "OpenAPI 文档，供导入 OpenAPI 的平台使用",
        "see": "5. 查看智能体做了什么",
        "see_note": "运行前发送第一行，运行后发送另外两行。第二行列出这次运行改动的每个字段，以及改动前后的值。"
                    "第三行列出智能体的每次调用及其结果：<code>answered</code>（已应答）、<code>refused</code>（已拒绝）"
                    "或 <code>applied</code>（已执行）。",
    },
    "zh-TW": {
        "title": "將 AI 代理連接到{name}（模擬）",
        "back": "返回{name}",
        "intro": "公司的每個系統都有自己的 MCP 網址。選擇 AI 代理的工作需要的系統，以及 AI 代理在其中可以做什麼，"
                 "本頁就會寫出已填好本服務網址的專案檔案和檢查用的指令。",
        "key": "把 <code>YOUR_KEY</code> 換成啟動本服務時設定的金鑰（<code>{setting}</code> 設定）。此頁不顯示金鑰。",
        "no_key": "本服務已關閉金鑰驗證，所以這裡的內容都不帶金鑰。",
        "pick": "1. 選擇",
        "systems": "系統",
        "may": "AI 代理可以做什麼",
        "sep": "。",
        "read,draft": "讀取和儲存草稿",
        "read,draft_note": "工具清單只包含讀取或儲存草稿的工具。公司的資料不會被修改。",
        "read": "只讀取",
        "read_note": "工具清單只包含讀取的工具。",
        "all": "全部，包括修改",
        "all_note": "用於測試會執行操作的 AI 代理。先標記執行起點，執行後再查看變更（見第 5 節）。",
        "few": "每個系統都會把自己的工具加入 AI 代理的工具清單，所以只連接工作需要的系統。",
        "write": "寫出檔案和指令",
        "check": "2. 檢查網址和金鑰",
        "check_note": "它會回傳公司日期和各類記錄的數量。回傳 401 表示金鑰不對。在 Windows PowerShell 中請寫 "
                      "<code>curl.exe</code>。",
        "check_note_off": "它會回傳公司日期和各類記錄的數量。在 Windows PowerShell 中請寫 <code>curl.exe</code>。",
        "file": "3. 供 MCP 用戶端使用的專案檔案",
        "file_note": "讀取 <code>mcpServers</code> 檔案的 MCP 用戶端可以直接使用這些項目。如果你的用戶端會讀取專案資料夾中的 "
                     "<code>.mcp.json</code>，就把它們儲存為該檔案；否則複製到用戶端自己的設定檔中。"
                     "第一次使用時，用戶端可能會請你確認其中的服務。",
        "other": "4. 其他 MCP 用戶端",
        "transport": "傳輸方式",
        "transport_v": "Streamable HTTP",
        "address": "網址",
        "sse": "舊的傳輸方式（SSE）",
        "key_row": "金鑰",
        "key_v": "請求標頭 <code>X-API-Key</code>，或 <code>Authorization: Bearer</code>",
        "key_off": "不需要：金鑰驗證已關閉",
        "limit": "限制 AI 代理可以做什麼",
        "limit_v": "在網址後加上 <code>?effects=read,draft</code> 或 <code>?effects=read</code>",
        "openapi": "OpenAPI 文件，供匯入 OpenAPI 的平台使用",
        "see": "5. 查看 AI 代理做了什麼",
        "see_note": "執行前傳送第一行，執行後傳送另外兩行。第二行列出這次執行變更的每個欄位，以及變更前後的值。"
                    "第三行列出 AI 代理的每次呼叫及其結果：<code>answered</code>（已回應）、<code>refused</code>（已拒絕）"
                    "或 <code>applied</code>（已執行）。",
    },
    "ja": {
        "title": "{name}（架空）に AI エージェントを接続する",
        "back": "{name}のトップページに戻る",
        "intro": "グループの各システムには、それぞれ MCP アドレスがあります。AI エージェントの業務に必要なシステムと、"
                 "そのシステムで AI エージェントに許可する操作を選ぶと、本サービスのアドレスを記入済みのプロジェクトファイルと"
                 "確認用のコマンドを、このページが作成します。",
        "key": "<code>YOUR_KEY</code> を、本サービスの起動時に設定した API キー（<code>{setting}</code> の設定）に"
               "置き換えてください。このページには API キーを表示しません。",
        "no_key": "本サービスでは API キーの確認が無効になっているため、ここに示す内容には API キーが含まれません。",
        "pick": "1. 選択",
        "systems": "システム",
        "may": "AI エージェントに許可する操作",
        "sep": "。",
        "read,draft": "読み取りと下書きの保存",
        "read,draft_note": "ツール一覧には、読み取りと下書きの保存を行うツールだけが入ります。グループのデータは変更されません。",
        "read": "読み取りのみ",
        "read_note": "ツール一覧には、読み取りを行うツールだけが入ります。",
        "all": "すべて（変更を含む）",
        "all_note": "操作を実行する AI エージェントのテスト用です。実行の前に起点を記録し、実行の後で変更内容を確認してください"
                    "（5 を参照）。",
        "few": "システムを一つ加えるごとに、そのシステムのツールが AI エージェントのツール一覧に加わります。"
               "業務に必要なシステムだけを接続してください。",
        "write": "ファイルとコマンドを作成",
        "check": "2. アドレスと API キーの確認",
        "check_note": "業務日付と記録の件数が返されます。401 が返された場合は、API キーが正しくありません。"
                      "Windows PowerShell では <code>curl.exe</code> と入力してください。",
        "check_note_off": "業務日付と記録の件数が返されます。Windows PowerShell では <code>curl.exe</code> と入力してください。",
        "file": "3. MCP クライアント用のプロジェクトファイル",
        "file_note": "<code>mcpServers</code> 形式のファイルを読み込む MCP クライアントは、これらの項目をそのまま使えます。"
                     "プロジェクトのフォルダーにある <code>.mcp.json</code> を読み込むクライアントであれば、このファイル名で保存してください。"
                     "そうでなければ、クライアント自体の設定ファイルにコピーしてください。初回の使用時に、"
                     "サーバーの承認を求めるクライアントもあります。",
        "other": "4. その他の MCP クライアント",
        "transport": "トランスポート",
        "transport_v": "Streamable HTTP",
        "address": "アドレス",
        "sse": "旧方式のトランスポート（SSE）",
        "key_row": "API キー",
        "key_v": "ヘッダー <code>X-API-Key</code>、または <code>Authorization: Bearer</code>",
        "key_off": "不要（API キーの確認が無効）",
        "limit": "AI エージェントに許可する操作の制限",
        "limit_v": "アドレスの末尾に <code>?effects=read,draft</code> または <code>?effects=read</code> を付けます",
        "openapi": "OpenAPI ドキュメント（OpenAPI を取り込むプラットフォーム向け）",
        "see": "5. AI エージェントが行ったことの確認",
        "see_note": "1 行目は実行の前に、残りの 2 行は実行の後に送ります。2 行目は、実行によって変更されたすべての項目を、"
                    "変更前と変更後の値とともに一覧にします。3 行目は、AI エージェントが行ったすべての呼び出しとその結果"
                    "（<code>answered</code>（応答済み）、<code>refused</code>（拒否）、<code>applied</code>（実行済み））を一覧にします。",
    },
}


def install_connect(app: FastAPI, *, name: str, notice: str, slug: str, key_setting: str,
                    systems: list[tuple[str, str]], auth_enabled: bool, lang: str = "en") -> None:
    """Add GET /connect to the service. systems is [(key, title)], in the order of the landing page."""
    t = TEXT[lang]
    style = STYLE.replace(CHINESE_FONTS, FONTS[lang]) if lang in FONTS else STYLE
    keys = [k for k, _ in systems]
    e = html.escape

    @app.get("/connect", include_in_schema=False)
    async def connect(request: Request):
        root = request.scope.get("root_path", "").rstrip("/")
        origin = f"{public_scheme(request)}://{request.headers.get('host', request.url.netloc)}{root}"
        # Only the names this company has are used, so nothing a visitor types into the address reaches the page.
        asked = set(request.query_params.getlist("system"))
        picked = [k for k in keys if k in asked] or keys
        choice = request.query_params.get("effects", "")
        if choice not in CHOICES:
            choice = "read,draft"

        key_header = f' -H "X-API-Key: {PLACEHOLDER}"' if auth_enabled else ""
        urls = {k: f"{origin}/{k}/mcp{CHOICES[choice]}" for k in picked}
        servers: dict = {}
        for k in picked:
            servers[f"{slug}-{k}"] = {"type": "http", "url": urls[k]}
            if auth_enabled:
                servers[f"{slug}-{k}"]["headers"] = {"X-API-Key": PLACEHOLDER}
        file_text = json.dumps({"mcpServers": servers}, indent=2, ensure_ascii=False)
        check_line = f'curl -s "{origin}/admin/state"{key_header}'
        see_lines = "\n".join([
            f'curl -s -X POST "{origin}/admin/mark"{key_header}',
            f'curl -s "{origin}/admin/changes?since=mark&values=true"{key_header}',
            f'curl -s "{origin}/admin/calls?since=mark"{key_header}',
        ])

        boxes = "".join(
            f'<label><input type="checkbox" name="system" value="{e(k)}"{" checked" if k in picked else ""}> '
            f"{e(title)} <code>{e(k)}</code></label>" for k, title in systems)
        radios = "".join(
            f'<label><input type="radio" name="effects" value="{c}"{" checked" if c == choice else ""}> '
            f"<b>{t[c]}</b>{t['sep']}{t[c + '_note']}</label>" for c in CHOICES)
        facts = [
            (t["transport"], t["transport_v"]),
            (t["address"], f"{e(origin)}/&lt;system&gt;/mcp"),
            (t["sse"], f"{e(origin)}/&lt;system&gt;/sse"),
            (t["key_row"], t["key_v"] if auth_enabled else t["key_off"]),
            (t["limit"], t["limit_v"]),
            (t["openapi"], f"{e(origin)}/&lt;system&gt;/openapi.json"),
        ]
        table = "<table>" + "".join(f"<tr><th>{a}</th><td>{b}</td></tr>" for a, b in facts) + "</table>"
        title = t["title"].format(name=name)
        key_text = t["key"].format(setting=e(key_setting)) if auth_enabled else t["no_key"]
        page = "".join([
            f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{e(title)}</title><style>{style}</style></head><body>",
            f'<p><a href="{e(root)}/">&larr; {e(t["back"].format(name=name))}</a></p>',
            f"<h1>{e(title)}</h1>",
            f"<p><b>{e(notice)}</b></p>",
            f"<p>{t['intro']}</p>",
            f"<p>{key_text}</p>",
            f"<h2>{t['pick']}</h2>",
            f'<form method="get" action="{e(root)}/connect">',
            f'<fieldset><legend>{t["systems"]}</legend><div class="grid">{boxes}</div></fieldset>',
            f"<fieldset><legend>{t['may']}</legend>{radios}</fieldset>",
            f"<p>{t['few']}</p>",
            f'<p><button type="submit">{t["write"]}</button></p></form>',
            f"<h2>{t['check']}</h2>",
            f'<pre id="check">{e(check_line)}</pre>',
            f"<p>{t['check_note'] if auth_enabled else t['check_note_off']}</p>",
            f"<h2>{t['file']}</h2>",
            f'<pre id="mcp-json">{e(file_text)}</pre>',
            f"<p>{t['file_note']}</p>",
            f"<h2>{t['other']}</h2>",
            table,
            f"<h2>{t['see']}</h2>",
            f'<pre id="see">{e(see_lines)}</pre>',
            f"<p>{t['see_note']}</p>",
            "</body></html>",
        ])
        return HTMLResponse(page)
