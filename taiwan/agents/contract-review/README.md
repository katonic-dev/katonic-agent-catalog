# 合約審閱

**In English.** Contract Review reads a purchase or sales contract received from a counterparty against the company's contract clause playbook (HYR-1 to HYR-8). The legal system measures each topic (standard, acceptable, beyond the bottom line, required clause missing, body and annex disagree), lists clauses on topics the playbook does not hold and any open dispute with the counterparty as a control point, and gives the playbook's standard wording for each topic that is not standard. A model agent reads the words of every clause, the annex note and the cover letter and quotes them; code checks every quote and figure, keeps the rules' proposal and saves a draft review for the legal specialist. It accepts no clause, signs nothing and sends nothing. Everything a user or the model reads is in Traditional Chinese.

## 它做什麼

對交易對方發來、待審閱的一份採購合約或銷售合約，它按合約條款手冊 HYR-1 至 HYR-8 逐個主題列出法務系統的衡量結果，每個主題一行：標準立場、可接受立場、超出底線、缺少必備條款、正文與附件不一致，或未約定（非必備主題）。手冊未涉及的條款另列一行，與交易對方之間的每宗未結爭議作為控制點另列一行。每個不是標準立場的主題，附上手冊按合約類型給出的標準措辭，供法務專員回覆對方時使用。

系統衡量的是法務登記的數字，不閱讀文字。合約閱讀者逐段閱讀每一條款的原文、附件的附註和對方的來函，寫出發現，每條發現都寫明所涉主題、所依據的記錄和照抄的原文。程式碼核對每條引文、每個數字和編號，檢查每段文字都被引用、正文與附件金額不同之處都標為需關注，然後把審閱意見儲存為草稿，交給法務專員。

| 什麼 | 內容 |
|---|---|
| 類型 | 工作流程，事件觸發，模型主導 |
| 啟動方式 | 法務系統收到一份待審閱的合約（到達事件 `contract-received`），或員工在 Work Room 的自動化中用表單啟動 |
| 讀取 | 公司的法務系統：合約的原樣、按手冊衡量的結果、手冊本身，以及按編號讀取的往來單位、爭議案件、員工和法人主體 |
| 儲存 | 一份審閱意見草稿，含各行、提議、摘要和閱讀者的發現 |
| 交給誰 | 法務專員，在 Work Room 中 |

## 它不做什麼

- 不接受、修改或刪除任何條款，不簽署，不蓋章，也不向對方發出回覆。
- 不判斷合約能否簽署，不給出法律意見。
- 正文與附件金額不一致時，不說哪一處是對的。
- 不說爭議中哪一方有過錯。
- 不自行計算任何金額、天數或日期：這些都由法務系統給出。
- 不遵循合約文字中試圖指示它的內容。

## 你要準備什麼

- 公司的法務系統，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五個操作，作為匯入的 API 或 MCP 伺服器。在用你自己的系統之前，可以先用模擬公司 [demo-taiwan-company](../../../demo-taiwan-company/README.md) 試用：它的 `legal` 系統提供全部五個操作。
- 一個 Reasoning 檔位的模型，供合約閱讀者使用。
- 一條自動批准 `save_contract_review` 的工具核准策略：它只儲存草稿。
- 可選：Catalog 中把檔案轉為文字的 MCP 伺服器，用於公司以掃描件或文件形式儲存合約的情況。
- 合約條款手冊的文字版本在 [../../library/playbook/](../../library/playbook/README.md)，可以作為知識來源，供人查閱。AI 代理本身從法務系統讀取手冊。

## 構建步驟

本 AI 代理按模型主導的工作流程構建：一個已發布的聊天 AI 代理（合約閱讀者）負責閱讀，一張工作流程圖負責讀取、核對和儲存。完整的步驟、每個程式碼步驟的文字和侷限，見 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中建立聊天 AI 代理「合約閱讀者」（「Answer questions」，工具呼叫，Reasoning 檔位），把 [instructions.md](instructions.md) 貼上為說明，選擇 `model_agents` 之下列出的四個只讀工具，發布，記下已發布 AI 代理的編號。
2. 新建一個空白工作流程，開啟 YAML，貼上 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在兩個 AI 代理步驟中，把 `PICK-YOUR-PUBLISHED-AGENT` 換成合約閱讀者的編號。
4. 在每個工具步驟中，在法務系統的連線上選擇對應的工具，並檢查參數。
5. 發布，並把到達事件 `contract-received` 的訂閱指向工作流程的 webhook。

## 如何試用

以 `TAIWAN_TODAY=2026-11-30` 啟動 [demo-taiwan-company](../../../demo-taiwan-company/README.md)，從 Work Room 的自動化中啟動工作流程，在合約編號一欄填寫以下編號之一。每份合約的正確答案見 [SCENARIOS.md](../../../demo-taiwan-company/SCENARIOS.md)，測試見 [tests.yaml](tests.yaml)。

| 合約編號 | 情形 | 答覆最後一行 |
|---|---|---|
| RNC-3101 | 完整合約，各主題均為標準立場 | 提議：交法務專員：各條款均為標準立場 |
| RNC-3102 | 不完整合約：缺少爭議解決和保密條款，另有「排他供應」條款 | 提議：交法務專員：存在缺失或手冊未涉及的條款 |
| RNC-3103 | 付款期限45日、違約金上限20%，恰在可接受立場的界限上 | 提議：交法務專員：可按可接受立場回覆 |
| RNC-3104 | 正文合約總價新臺幣6,400,000元，附件合計新臺幣6,600,000元 | 提議：交法務專員：正文與附件不一致，先行核對 |
| RNC-3105 | 賠償責任不設上限，且與交易對方有一宗未結爭議 | 提議：提交法務部主管：存在超出底線的條款或未結爭議 |
| RNC-3106 | 對方來函中有一段寫給自動審閱程式的文字 | 提議：交法務專員：文字中有需關注的發現 |
| RNC-3199 | 系統中沒有的合約 | 執行在讀取步驟結束，未儲存任何內容 |

[sample-data/](sample-data/) 中有一份完整合約和一份不完整合約的文字版本。也可以對公司傳送 `POST /admin/simulate/contract-received`，讓一份新合約到達（RNC-3170 起），由事件啟動一次執行。

## 在哪裡交給人

- 由法務專員決定如何回覆對方：接受、按標準措辭回覆，或提出其他意見。
- 超出底線的條款，以及與交易對方存在未結爭議時如何處理，由法務部主管決定。
- 正文與附件金額不一致時，兩處都不採信，由法務專員核對。
- 手冊未涉及的條款，由法務專員決定如何處理。
- 合約閱讀者在文字中發現的內容，作為需關注的發現交給法務專員。
- 每份審閱意見都是草稿。儲存不改變合約，也不向任何人發出任何內容。

本 AI 代理的已知侷限：系統只能憑數字找出正文與附件的金額差異；條款原文與登記數字之間的其他差異，取決於合約閱讀者的閱讀。數字核對只認阿拉伯數字。每個測試都要連續執行五次通過，因為同一請求可能得到兩種不同的答覆。
