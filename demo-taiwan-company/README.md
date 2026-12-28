# 榕汐集團（模擬）：demo-taiwan-company

**In English.** A simulated company for testing AI agents written in Traditional Chinese as used in Taiwan: Rongxi Group (榕汐集團), a manufacturing and trading group in Taiwan with about 1,500 staff and three entities, keeping its books in 新臺幣. It serves the four systems the agents of the [taiwan pack](../taiwan/README.md) read and save drafts to (registry, legal, finance, office), each with an OpenAPI 3.0.3 document and an MCP address (streamable HTTP and SSE). Agents save drafts; the changes (approving and booking a claim, sending a reply, releasing a contract for the seal, signing and registering a document) are made in the name of a member of staff and refused when a procedure forbids them, and no agent of the pack holds one. Every record, rule, operation description and reply a model reads is in Traditional Chinese; operation names, field names and record ids are ASCII. Invoices are 統一發票 with simulated 統一編號 and 5% 營業稅, and official documents (公文) are written in the Taiwan form, with 民國 dates and 字第 document numbers. The same company date gives the same data on every start. Nothing here describes a real company, product, body, court or person, and no law is cited: the positions the agents check against are the company's own rules.

榕汐集團是模擬的公司，本服務中的每一名員工、每一家往來單位、每一份合約、每一宗爭議、每一張報銷單和統一發票、每一份公文以及每一條記錄都是模擬的。它模擬一家臺灣製造與貿易集團的業務系統，約1,500名員工，三家法人主體，以新臺幣記帳，供 [taiwan 包](../taiwan/README.md)的 AI 代理讀取和儲存草稿。

## 系統

| 系統 | 路徑 | 儲存的內容 | 操作 |
|---|---|---|---|
| 組織與往來單位 | /registry | 三家法人主體（RNB-）、八個部門（RND-）、記錄中提到的員工（RNE-）、往來單位（RNP-） | 7，均只讀 |
| 法務 | /legal | 合約條款手冊（HYR-1 至 HYR-8）、待審閱的合約（RNC-）、爭議案件（RNZ-）、合約審閱意見草稿、合約作業程序（HYC-1 至 HYC-4）、回覆草稿、回覆的送出和用印的核准 | 14：10 個只讀，2 個儲存草稿，2 個變更 |
| 財務 | /finance | 公司費用報銷辦法（FYR-1 至 FYR-7）、報銷單及所附統一發票和附註（FYD-）、報銷審核意見草稿、報銷作業程序（FYC-1 至 FYC-7）、報銷傳票（FYP-） | 14：9 個只讀，1 個儲存草稿，4 個變更 |
| 行政部 | /office | 公文處理規定（WSR-1 至 WSR-8）和公文用語（WSY-1 至 WSY-10）、發文登記（WSF-）、待校核的公文草稿（WSD-）、公文校核意見草稿、公文作業程序（WSC-1 至 WSC-5）、用印登記（WSS-） | 16：10 個只讀，1 個儲存草稿，5 個變更 |

每個系統在 `/<系統>/openapi.json` 給出 OpenAPI 文件，在 `/<系統>/docs` 給出介面文件頁（不從網際網路載入任何內容），在 `/<系統>/mcp` 和 `/<系統>/sse` 給出 MCP 網址。每個操作都寫明它對資料做什麼（`x-effect` 為 `read`、`draft` 或 `change`），POST 操作的摘要以（只讀）、（草稿）或（變更）結尾。這裡沒有任何操作會簽署合約、實際蓋章、付款、向本服務之外發出任何內容或刪除記錄。

變更以一名員工的名義作出，請求中寫明其員工編號（RNE-）。各系統的作業程序寫明誰可以做什麼：核准或退回報銷單、補件後重新提交、入帳和沖銷，送出給交易對方的回覆、核准合約用印，修改公文、改編發文字號、決行、發文登記和用印登記。系統自行重新衡量記錄，作業程序不允許的返回 409，寫明理由、數字和條目，並說明沒有變更任何內容。這些變更操作沒有交給任何 AI 代理。

每個系統的記錄和每個 AI 代理的正確答案見 [SCENARIOS.md](SCENARIOS.md)。

## 啟動

```
pip install -r requirements.txt
TAIWAN_TODAY=2026-11-30 TAIWAN_API_KEY=換成你的金鑰 uvicorn main:app --port 8080
```

然後開啟 http://localhost:8080/ 檢視各系統，或用金鑰讀取一份合約：

```
curl -H "X-API-Key: 換成你的金鑰" http://localhost:8080/legal/contracts/RNC-3101/review
```

| 設定 | 作用 |
|---|---|
| `TAIWAN_TODAY` | 公司日期，格式 YYYY-MM-DD。資料中的每個日期都由它推算，同一日期每次啟動得到同樣的資料。不設定時為當天 |
| `TAIWAN_API_KEY` | 金鑰，放在 `X-API-Key` 標頭或 `Authorization: Bearer` 中。在筆電上不設定時，產生一個並列印一次；在叢集上必須設定 |
| `TAIWAN_AUTH=off` | 關閉金鑰驗證，只能在自己的電腦上使用；在叢集上會被拒絕 |
| `TAIWAN_PUBLIC_SCHEME` | 設為 http 或 https 時，對外網址一律使用這個協定；閘道在前端終止 TLS 時使用 |
| `TAIWAN_WEBHOOKS`、`TAIWAN_WEBHOOK_HOSTS` | 到達事件的訂閱（JSON 列表）和允許傳送到的主機 |
| `DATA_DIR` | 把狀態寫入這個目錄下的一個 JSON 檔案；不設定時只儲存在記憶體中 |

## 連接 AI 代理

在執行中的服務上開啟 `/connect`，首頁有連結。選擇系統以及 AI 代理可以做什麼，頁面就會寫出已填好本服務網址的內容：檢查網址和金鑰的一行指令、供 MCP 用戶端使用的 `.mcp.json` 專案檔案、供其他用戶端使用的連線資訊，以及標記一次執行並查看 AI 代理做了什麼的三個請求。頁面不顯示金鑰，檔案和指令中以 `YOUR_KEY` 代替。頁面預設提供只讀取和儲存草稿的網址，所以在選擇完整網址之前，由此連接的 AI 代理無法修改任何資料。

每個工具定義都是標準的 JSON Schema。OpenAPI 文件是 3.0 版，它用自己的方式寫「大於」（`"exclusiveMinimum": true`），模型服務商會拒絕這樣寫的工具清單。所以 MCP 工具清單用標準方式寫同一個限制，`tests/test_tool_definitions_are_standard.py` 會檢查每個工具。

## 測試人員的操作

| 操作 | 作用 |
|---|---|
| `POST /admin/reset` | 全部資料恢復到初始狀態 |
| `POST /admin/reset/<系統>` | 只恢復該系統改動過的資料 |
| `POST /admin/simulate/contract-received` | 一份待審閱的合約到達（RNC-3170 起），並通知訂閱者 |
| `POST /admin/simulate/contract-revised` | RNC-3104 的修正版到達（與 contract-received 使用同一串編號），並通知訂閱者 |
| `POST /admin/simulate/expense-claim-submitted` | 一份報銷單提交到財務（FYD-5170 起），並通知訂閱者 |
| `POST /admin/simulate/larger-expense-claim-submitted` | 一份金額較大的報銷單提交到財務（與 expense-claim-submitted 使用同一串編號，三份依次輪替），並通知訂閱者 |
| `POST /admin/simulate/document-submitted` | 一份待校核的公文草稿到達（WSD-4170 起），並通知訂閱者 |
| `POST /admin/simulate/faulty-document-submitted` | 一份有錯誤的簽到達：沒有決行人和承辦人，發文字號跳號（與 document-submitted 使用同一串編號），並通知訂閱者 |
| `GET /admin/changes`、`GET /admin/calls` | 與初始資料相比改動了什麼，呼叫了哪些操作；`POST /admin/mark` 之後可以加 `?since=mark` |

## 資料的規則

- 模擬資料。沒有真實的公司、產品、機構、法院或個人，不引用任何法律條文。`tests/test_api.py` 中的 `REAL_NAMES` 是測試讀取的名單。
- 每個日期都由公司日期推算。記錄中沒有「昨天」「上週」「三天前」「星期一」之類隨閱讀之日而變的說法。
- 記錄編號由二至四個大寫字母、一個連字元和其餘部分組成。每個字首只屬於一個記錄集，並且都不與 china 包的字首重疊：RNB、RND、RNE、RNP（組織與往來單位，RN 取自「榕」），HYR、HYC、RNC、RNZ（法務：合約條款手冊、合約作業程序、合約、爭議），FYR、FYC、FYD、FYP（財務：費用報銷辦法、報銷作業程序、報銷單、傳票），WSR、WSY、WSC、WSF、WSS、WSD（行政部：公文處理規定、公文用語、公文作業程序、發文登記、用印登記、公文草稿）。
- 統一發票號碼寫作字軌 SM 加八位數字，統一編號為八位數字，都是模擬的：每個統一編號都不符合檢查碼，發票號碼不對應任何真實的配號。它們不是記錄編號。
- 金額以新臺幣寫作 新臺幣6,400,000元，統一發票的總計含5%營業稅。合約和報銷單的日期寫作 2026年11月30日；公文以民國紀年寫作 115年11月30日，發文字號寫作 榕汐行字第1150000023號。

## 測試

```
pip install -r requirements-dev.txt
pytest -q
```

測試也會用本公司檢查 [taiwan 包](../taiwan/README.md)的 AI 代理資料夾，並在本地執行每個工作流程的程式碼步驟。`tools/` 中的指令碼寫出由資料和程式碼產生的頁面：`join_scenarios.py` 寫出 SCENARIOS.md，`make_workflow_files.py` 寫出各工作流程的程式碼步驟檔案，`make_playbook_documents.py` 寫出 `taiwan/library/playbook/` 中的手冊和合約作業程序檔案，`make_expense_rule_documents.py` 寫出 `taiwan/library/expense-rules/` 中的費用報銷辦法和報銷作業程序檔案，`make_document_rules.py` 寫出 `taiwan/library/document-rules/` 中的公文處理規定、公文用語和公文作業程序檔案。
