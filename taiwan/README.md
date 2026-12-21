# 為臺灣企業打造的 AI AI 代理：6 個帶測試的範例

**In English.** Six AI agent examples for companies in Taiwan, written natively in Traditional Chinese and built on the Katonic platform: contract review against the company's own contract clause playbook, the check of an expense claim and its invoices against the company's own expense rules, the check of a draft internal official document against the company's own document rules, the review of a supplier's bid to a tender the company runs, against the company's own tender rules, the check of a marketing copy draft for 小紅書 and 抖音 against the company's own copy rules, and the handling of an after-sales ticket against the company's own after-sales rules. It is specified against one simulated company, Rongxi Group (榕汐集團), a manufacturing and trading group in Taiwan with about 1,500 staff, whose systems run with their tests in [demo-taiwan-company](../demo-taiwan-company/README.md). Everything a user or the model reads is in Chinese: the records, the rules, the instructions, the tests and the replies. Code, operation names and record ids stay in ASCII. Each agent prepares the work and a named person decides; no agent accepts, signs, seals, scores a bid, sends or pays.

6 個 AI AI 代理範例，為臺灣企業打造，用繁體中文原生編寫，構建在 Katonic 平臺上。它們依據一家模擬公司編寫：榕汐集團，一家位於臺灣的製造與貿易集團，約1,500名員工，下設製造和貿易兩家企業，以新臺幣記帳。它的業務系統連同測試在 [demo-taiwan-company](../demo-taiwan-company/README.md) 中執行，合約條款手冊在 [library/playbook](library/playbook/README.md) 中，公司費用報銷辦法在 [library/expense-rules](library/expense-rules/README.md) 中，公文處理規定在 [library/document-rules](library/document-rules/README.md) 中，招標管理辦法在 [library/tender-rules](library/tender-rules/README.md) 中，營銷文案管理規定在 [library/copy-rules](library/copy-rules/README.md) 中，售後服務規定在 [library/service-rules](library/service-rules/README.md) 中，都可作為知識來源。

每個AI 代理都遵循一條規則：它準備工作，由一位具名的人作決定。沒有AI 代理會接受條款、簽署、蓋章、批准報銷、編髮文字號、決行、評標定標、釋出文案、答覆客戶、批准退貨退款或賠償、向外發出任何內容或付款。答覆的最後一行把決定交給一個具名的崗位。

## 閱讀下表之前要知道的三件事

- **模型主導的工作流程。** 系統衡量數字，模型閱讀文字，程式碼核對模型的回答：每條引文、每個數字和編號都要與讀到的記錄一致，由人寫下的每段文字都要被引用，系統列出的每一處可能不一致之處都要標為需關注。不合格的回答退回一次，第二次仍不合格的，執行停止，不儲存任何內容。
- **系統負責計算。** 金額、合計、天數和立場都由公司的系統給出，每個都附一句說明。AI 代理的工作是閱讀。數字恰在界限上時，系統的說明寫明落在哪一邊。
- **公司自己的制度。** AI 代理依據的立場是公司的制度，儲存在 `library/` 中。頁面和資料不引用任何法律條文，不提及任何真實的公司、產品、機構、法院或個人。

## AI 代理

| # | AI 代理 | 做什麼 | 型別和形式 | 人在哪裡使用 |
|---|---|---|---|---|
| | **法務與合約** | | | |
| 1 | [合約審閱](agents/contract-review/) | 對交易對方發來的採購或銷售合約，按合約條款手冊 HYR-1 至 HYR-8 逐個主題列出立場，另列缺少的必備條款、手冊未涉及的條款、正文與附件的金額差異和未結爭議，附手冊標準措辭，交法務專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **財務與報銷** | | | |
| 2 | [統一發票與費用報銷審核](agents/expense-claim-check/) | 對員工提交的報銷單，按公司費用報銷辦法 FYR-1 至 FYR-7 逐行列出缺少發票、金額不一致、買受人不符、不在報銷期限內或超出限額，另列重複的發票號碼和核決層級；閱讀者判斷文字所支持的費用類別，交財務專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **行政部** | | | |
| 3 | [公文撰寫與校核](agents/official-document-check/) | 對部門提交的公文草稿（通知、請示、報告、函、會議紀錄），按公文處理規定 WSR-1 至 WSR-7 逐項列出要素、發文字號、標題、一文一事、附件、決行層級和日期的校核結果，另列重號的發文字號，按公文用語整理校核稿，交行政部文書專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **採購與招標** | | | |
| 4 | [投標檔案審閱](agents/bid-document-review/) | 公司作為採購方發起招標，對供應商遞交的投標檔案，按招標管理辦法 ZBR-1 至 ZBR-8 逐條列出遞交時間、資格證明檔案、投標保證金、投標有效期、報價計算、最高限價、交貨期和偏離宣告的衡量結果；閱讀者對照招標品名的要求閱讀投標函、偏離表、技術響應、報價附註和附註，找出未宣告的偏離和附加條件，交採購專員。不評分、不排序、不說由誰中標 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **品牌營銷** | | | |
| 5 | [營銷文案校核](agents/marketing-copy-check/) | 對品牌營銷部為小紅書和抖音擬寫的文案草稿，按營銷文案管理規定 YXR-1 至 YXR-7 逐項列出促銷價與立減金額、促銷期、產品引數、賣點依據、促銷說明、標題與話題標籤和審核人的校核結果，另列促銷價與立減金額不一致之處；閱讀者找出禁用詞、沒有賣點依據的功效宣稱、與登記不一致的數字和與其他品牌的比較，只為標出的原文擬寫改寫，交品牌專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |
| | **客戶服務與售後** | | | |
| 6 | [客服工單處理](agents/service-ticket-handling/) | 對客戶提出的售後工單，按售後服務規定 SHR-1 至 SHR-8 逐個條目列出保修期、退貨期限、運費、上門響應時限、賠償上限、交售後主管和答覆期限的衡量結果，另列同一貨物此前的工單；閱讀者判斷客戶實際提出的訴求，讀出與記錄不符的說法和人為損壞、安全事故、對外投訴等情形，並起草只寫規定所給內容的回覆草稿，交售後專員 | 工作流程，事件觸發，模型主導 | Work Room，自動化 |

目錄中各包的全部AI 代理：[all agents](../docs/all-agents.md)。

## AI 代理如何連線公司的系統

1. **匯入的 API。** 公司把已有 API 的 OpenAPI 檔案交給平臺，每個操作成為一個工具。
2. **MCP 伺服器**，執行在公司自己的叢集中。
3. **知識來源。** 公司自己的制度檔案，按每位讀者的許可權編入索引。

在連線你自己的系統之前，模擬公司 [`demo-taiwan-company/`](../demo-taiwan-company/README.md) 提供前兩種方式，它的[場景頁](../demo-taiwan-company/SCENARIOS.md)給出每個用例的正確答案。

## 模擬資料

榕汐集團並不存在。本包中它的每一名員工、每一家往來單位、每一份合約和每一條記錄都是模擬的，出現之處都標明是模擬的。
