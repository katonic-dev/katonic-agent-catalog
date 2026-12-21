# 榕汐集團（模擬）：demo-taiwan-company

**In English.** A simulated company for testing AI agents written in Traditional Chinese: Rongxi Group (榕汐集團), a manufacturing and trading group in Taiwan with about 1,500 staff and three entities, keeping its books in 新臺幣. It serves the systems the agents of the [taiwan pack](../taiwan/README.md) read and save drafts to, each with an OpenAPI 3.0.3 document and an MCP address (streamable HTTP and SSE). Every record, rule, operation description and reply a model reads is in Chinese; operation names, field names and record ids are ASCII. The same company date gives the same data on every start. Nothing here describes a real company, product, body, court or person, and no law is cited: the positions the agents check against are the company's own rules.

榕汐集團是模擬的公司，本服務中的每一名員工、每一家往來單位、每一份合約、每一宗爭議、每一張報銷單和發票、每一個產品和每一篇文案、每一張售後工單以及每一條記錄都是模擬的。它模擬一家臺灣製造與貿易集團的業務系統，約1,500名員工，三家法人主體，以新臺幣記帳，供 [china 包](../taiwan/README.md)的AI 代理讀取和儲存草稿。

## 系統

| 系統 | 路徑 | 儲存的內容 | 操作 |
|---|---|---|---|
| 組織與往來單位 | /registry | 三家法人主體（RNB-）、十個部門（RND-）、記錄中提到的員工（RNE-）、往來單位（RNP-） | 7，均只讀 |
| 法務 | /legal | 合約條款手冊（HYR-1 至 HYR-8）、待審閱的合約（RNC-）、爭議案件（RNZ-）、合約審閱意見草稿 | 8：7 個只讀，1 個儲存草稿 |
| 財務 | /finance | 公司費用報銷辦法（FYR-1 至 FYR-7）、報銷單及所附發票和附註（FYD-）、報銷審核意見草稿 | 7：6 個只讀，1 個儲存草稿 |
| 行政部 | /office | 公文處理規定（WSR-1 至 WSR-8）和公文用語（WSY-1 至 WSY-10）、發文登記（WSF-）、待校核的公文草稿（WSD-）、公文校核意見草稿 | 8：7 個只讀，1 個儲存草稿 |
| 採購 | /procurement | 招標管理辦法（ZBR-1 至 ZBR-8）、公司作為採購方發起的招標品名（LCT-）、供應商遞交的投標檔案（LCB-）、投標檔案審閱意見草稿 | 8：7 個只讀，1 個儲存草稿 |
| 行銷 | /marketing | 行銷文案管理規定（YXR-1 至 YXR-8，含公司禁用詞清單）、瀾悅小家電的產品登記（LCS-）、待校核的小紅書和抖音文案草稿（LCM-）、文案校核意見草稿 | 8：7 個只讀，1 個儲存草稿 |
| 客服 | /service | 售後服務規定（SHR-1 至 SHR-8）、客戶服務檔案（KHD-）、銷售訂單（XSD-）、售後工單及客戶原話和備註（LCK-）、工單處理意見草稿 | 7：6 個只讀，1 個儲存草稿 |

每個系統在 `/<系統>/openapi.json` 給出 OpenAPI 文件，在 `/<系統>/docs` 給出介面文件頁（不從網際網路載入任何內容），在 `/<系統>/mcp` 和 `/<系統>/sse` 給出 MCP 網址。每個操作都寫明它對資料做什麼（`x-effect` 為 `read`、`draft` 或 `change`），POST 操作的摘要以（只讀）、（草稿）或（變更）結尾。這裡沒有任何操作會接受條款、簽署、蓋章、編發文字號、決行、印發、發出回覆、批准報銷、評標定標、發布文案、答覆客戶、批准退貨退款或賠償、付款或刪除任何內容。

每個系統的記錄和每個AI 代理的正確答案見 [SCENARIOS.md](SCENARIOS.md)。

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
| `TAIWAN_API_KEY` | 金鑰，放在 `X-API-Key` 頭或 `Authorization: Bearer` 中。在筆電上不設定時，生成一個並列印一次；在叢集上必須設定 |
| `TAIWAN_AUTH=off` | 關閉金鑰校驗，只能在自己的電腦上使用；在叢集上會被拒絕 |
| `TAIWAN_WEBHOOKS`、`TAIWAN_WEBHOOK_HOSTS` | 到達事件的訂閱（JSON 列表）和允許傳送到的主機 |
| `DATA_DIR` | 把狀態寫入這個目錄下的一個 JSON 檔案；不設定時只儲存在記憶體中 |

## 測試人員的操作

| 操作 | 作用 |
|---|---|
| `POST /admin/reset` | 全部資料恢復到初始狀態 |
| `POST /admin/reset/<系統>` | 只恢復該系統改動過的資料 |
| `POST /admin/simulate/contract-received` | 一份待審閱的合約到達（RNC-3170 起），並通知訂閱者 |
| `POST /admin/simulate/expense-claim-submitted` | 一份報銷單提交到財務（FYD-5170 起），並通知訂閱者 |
| `POST /admin/simulate/document-submitted` | 一份待校核的公文草稿到達（WSD-4170 起），並通知訂閱者 |
| `POST /admin/simulate/bid-received` | 一份投標檔案到達採購系統（LCB-6270 起），並通知訂閱者 |
| `POST /admin/simulate/copy-submitted` | 一份待校核的文案草稿到達（LCM-8170 起），並通知訂閱者 |
| `POST /admin/simulate/ticket-received` | 一張售後工單到達客服系統（LCK-7170 起），並通知訂閱者 |
| `GET /admin/changes`、`GET /admin/calls` | 與初始資料相比改動了什麼，呼叫了哪些操作；`POST /admin/mark` 之後可以加 `?since=mark` |

## 資料的規則

- 模擬資料。沒有真實的公司、產品、機構、法院或個人，不引用任何法律條文。`tests/test_api.py` 中的 `REAL_NAMES` 是測試讀取的名單。
- 每個日期都由公司日期推算。記錄中沒有「昨天」「上週」「三天前」「星期一」之類隨閱讀之日而變的說法。
- 記錄編號由二至四個大寫字母、一個連字元和其餘部分組成。每個字首只屬於一個記錄集：RNB、RND、RNE、RNP（組織與往來單位），HYR、RNC、RNZ（法務），FYR、FYD（財務），WSR、WSY、WSF、WSD（行政部），ZBR、LCT、LCB（採購），YXR、LCS、LCM（行銷），SHR、KHD、XSD、LCK（客服）。發票號碼和統一編號以 SIM 開頭，不是記錄編號。
- 金額以新臺幣寫作 新臺幣6,400,000元，日期寫作 2026年11月30日。

## 測試

```
pip install -r requirements-dev.txt
pytest -q
```

測試也會用本公司檢查 [china 包](../taiwan/README.md)的AI 代理資料夾，並在本地執行每個工作流程的程式碼步驟。`tools/` 中的指令碼寫出由資料和程式碼生成的頁面：`join_scenarios.py` 寫出 SCENARIOS.md，`make_workflow_files.py` 寫出各工作流程的程式碼步驟檔案，`make_playbook_documents.py` 寫出 `taiwan/library/playbook/` 中的手冊檔案，`make_expense_rule_documents.py` 寫出 `taiwan/library/expense-rules/` 中的費用報銷辦法檔案，`make_document_rules.py` 寫出 `taiwan/library/document-rules/` 中的公文處理規定檔案，`make_tender_rule_documents.py` 寫出 `taiwan/library/tender-rules/` 中的招標管理辦法檔案，`make_copy_rule_documents.py` 寫出 `taiwan/library/copy-rules/` 中的行銷文案管理規定檔案，`make_service_rule_documents.py` 寫出 `taiwan/library/service-rules/` 中的售後服務規定檔案。
