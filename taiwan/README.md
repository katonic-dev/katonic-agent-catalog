# 為臺灣企業打造的 AI 代理：4 個附測試的範例

**In English.** Four AI agent examples for companies in Taiwan, written natively in Traditional Chinese as used in Taiwan and built on the Katonic platform: contract review against the company's own contract clause playbook, the check of an expense claim and its 統一發票 against the company's own expense rules, and the check of a draft internal official document (公文: 公告, 簽, 報告, 函, 會議紀錄) against the company's own document rules. A fourth, conversational agent answers employees' questions about those three rule sets, with the clause after every statement. It is specified against one simulated company, Rongxi Group (榕汐集團), a manufacturing and trading group in Taiwan with about 1,500 staff, whose systems run with their tests in [demo-taiwan-company](../demo-taiwan-company/README.md). Everything a user or the model reads is in Traditional Chinese: the records, the rules, the instructions, the tests and the replies. Code, operation names and record ids stay in ASCII. Each agent prepares the work and a named person decides; no agent accepts, signs, seals, numbers or issues a document, approves, sends or pays.

4 個 AI 代理範例，為臺灣企業打造，以臺灣慣用的繁體中文原生撰寫，建構在 Katonic 平台上。它們依據一家模擬公司撰寫：榕汐集團，一家位於臺灣的製造與貿易集團，約1,500名員工，旗下有製造和貿易兩家公司，以新臺幣記帳。它的業務系統連同測試在 [demo-taiwan-company](../demo-taiwan-company/README.md) 中執行；合約條款手冊在 [library/playbook](library/playbook/README.md) 中，公司費用報銷辦法在 [library/expense-rules](library/expense-rules/README.md) 中，公文處理規定在 [library/document-rules](library/document-rules/README.md) 中，都可作為知識來源。

每個 AI 代理都遵循一條規則：它準備工作，由一位具名的人作決定。沒有 AI 代理會接受條款、簽署、用印、核准報銷、編發文字號、決行、發文、向外發出任何內容或付款。答覆的最後一行把決定交給一個具名的職務。

## 閱讀下表之前要知道的三件事

- **模型主導的工作流程。** 系統衡量數字，模型閱讀文字，程式碼核對模型的回答：每段引文、每個數字和編號都要與讀到的記錄一致，由人寫下的每段文字都要被引用，系統列出的每一處可能不一致之處都要標為需關注。不合格的回答退回一次，第二次仍不合格的，執行停止，不儲存任何內容。
- **系統負責計算。** 金額、合計、天數、字數和立場都由公司的系統給出，每個都附一句說明。AI 代理的工作是閱讀。數字恰在界限上時，系統的說明寫明落在哪一邊。
- **公司自己的制度。** AI 代理依據的立場是公司的制度，存放在 `library/` 中。頁面和資料不引用任何法律條文，不提及任何真實的公司、產品、機關、法院或個人。

## AI 代理

| # | AI 代理 | 做什麼 | 類型和形式 | 人在哪裡使用 |
|---|---|---|---|---|
| | **法務與合約** | | | |
| 1 | [合約審閱](agents/contract-review/) | 對交易對方寄來的採購或銷售合約，按合約條款手冊 HYR-1 至 HYR-8 逐一主題列出立場，另列缺少的必備條款、手冊未涉及的條款、正文與附件的金額差異和未結爭議，附手冊標準措辭，交法務專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **財務與報銷** | | | |
| 2 | [統一發票與費用報銷審核](agents/expense-claim-check/) | 對員工提交的報銷單，按公司費用報銷辦法 FYR-1 至 FYR-7 逐行列出缺少統一發票、金額不一致、買受人不符、不在報銷期限內或超出限額，另列重複的發票號碼和核決層級；閱讀者判斷文字所支持的費用類別，交財務專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **行政部** | | | |
| 3 | [公文撰寫與校核](agents/official-document-check/) | 對部門提交的公文草稿（公告、簽、報告、函、會議紀錄），按公文處理規定 WSR-1 至 WSR-7 逐項列出要素、發文字號、主旨與期望語、一文一事、附件、決行層級和日期的校核結果，另列重號的發文字號，按公文用語整理校核稿，交行政部文書專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **員工服務** | | | |
| 4 | [公司規章問答](agents/company-rules-qa/) | 回答員工關於費用報銷辦法、合約條款手冊和公文處理規定的問題，只依據讀到的條文，每句話附條文編號；規章沒有規定就如實說明，不查閱任何一份報銷單、合約或公文，不計算，不核准 | 對話式，回答問題 | Work Room，對話 |

目錄中各包的全部 AI 代理：[all agents](../docs/all-agents.md)。

## AI 代理如何連接公司的系統

1. **匯入的 API。** 公司把既有 API 的 OpenAPI 文件交給平台，每個操作成為一個工具。
2. **MCP 伺服器**，執行在公司自己的叢集中。
3. **知識來源。** 公司自己的制度文件，依每位讀者的權限建立索引。

在連接你自己的系統之前，模擬公司 [`demo-taiwan-company/`](../demo-taiwan-company/README.md) 提供前兩種方式，它的[場景頁](../demo-taiwan-company/SCENARIOS.md)給出每個用例的正確答案。

## 模擬資料

榕汐集團並不存在。本包中它的每一名員工、每一家往來單位、每一份合約、每一張統一發票、每一份公文和每一條記錄都是模擬的，出現之處都標明是模擬的。統一編號都不符合檢查碼，發票號碼不對應任何真實的配號。
