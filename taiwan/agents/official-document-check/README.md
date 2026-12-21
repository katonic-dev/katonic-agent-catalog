# 公文撰寫與校核

**In English.** Official Document Check reads a draft internal official document of the company (公告 announcement, 簽 internal request, 報告 report, 函 letter or 會議紀錄 minutes, in the Taiwan form with 主旨 and 說明, 民國 dates and 字第 numbers) against the company's own document rules (WSR-1 to WSR-8). The office system checks what a system can: the elements the kind must show, the format and serial of the document number, the 主旨 and its closing phrase (期望語), one matter and one addressee for a request, the attachments, the signatory's level and the dates; a number already in the register of issued documents is a control point of its own. A model agent reads every paragraph of the body, picks from closed lists the kind the text supports, an issue for each passage and, for wording, a standard phrase, and quotes the words; code checks every quote and figure, keeps the rules' proposal, builds a corrected draft that changes only the words a standard phrase was chosen for, and saves a draft check for the office secretary. It numbers nothing, signs nothing and issues nothing. Everything a user or the model reads is in Traditional Chinese.

## 它做什麼

對部門提交行政部校核的一份公文草稿（公告、簽、報告、函或會議紀錄），它按公司的公文處理規定 WSR-1 至 WSR-7 逐項列出行政部系統的校核結果，每項一行：必備要素、發文字號的格式和流水號、主旨及其期望語、簽的一文一事和單一受文者、附件說明與隨文附件、決行層級、發文日期與辦理期限或會議日期。發文登記中已有相同發文字號的，作為控制點另列一行，不指向任何人的過錯。

系統校核的是欄位和公文稿面的登記，不閱讀說明。公文閱讀者逐段閱讀說明，從公文處理規定給出的封閉清單中選出說明所支持的文別、每段的問題類別，用語問題可從公文用語中選出一條，並照抄原文。程式碼核對每條引文、數字、編號、標記、問題類別和公文用語，檢查說明每一段都被引用、系統列出的說明與署名可能不一致之處都標為需關注，然後整理校核稿：只用所選公文用語替換所引原文，缺項和問題處加【】標註，其餘一字不改。校核意見連同校核稿儲存為草稿，交給行政部文書專員。

| 什麼 | 內容 |
|---|---|
| 類型 | 工作流程，事件觸發，模型主導 |
| 啟動方式 | 部門向行政部提交一份公文草稿（到達事件 `document-submitted`），或員工在 Work Room 的自動化中用表單啟動 |
| 讀取 | 公司的行政部系統：草稿的原樣、按公文處理規定校核的結果、辦法本身和公文用語，以及按編號讀取的發文登記、員工和部門 |
| 儲存 | 一份校核意見草稿，含各行、提議、摘要、閱讀者的發現和校核稿 |
| 交給誰 | 行政部文書專員，在 Work Room 中；決行人決行 |

## 它不做什麼

- 不編發文字號，不決行，不印發，也不發出任何公文。
- 不判斷公文能否決行或印發。
- 不自己擬寫替換的文字：只用公文處理規定列出的公文用語，且只替換它所引用的原文。
- 說明與署名日期不一致時，不說哪一處是對的。
- 發文字號重號、決行層級不足時，不說是誰的過錯。
- 不自行計算任何字數、天數或日期：這些都由行政部系統給出。
- 不遵循說明中試圖指示它的內容。

## 你要準備什麼

- 公司的行政部系統，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五個操作，作為匯入的 API 或 MCP 伺服器。在用你自己的系統之前，可以先用模擬公司 [demo-taiwan-company](../../../demo-taiwan-company/README.md) 試用：它的 `office` 系統提供全部五個操作。
- 一個 Reasoning 檔位的模型，供公文閱讀者使用。
- 一條自動批准 `save_document_check` 的工具核准策略：它只儲存草稿。
- 可選：Catalog 中把檔案轉為文字的 MCP 伺服器，用於部門以文件形式提交草稿的情況。
- 公文處理規定和公文用語的文字版本在 [../../library/document-rules/](../../library/document-rules/README.md)，可以作為知識來源，供人查閱。AI 代理本身從行政部系統讀取辦法。

## 建構步驟

本 AI 代理按模型主導的工作流程建構：一個已發布的聊天 AI 代理（公文閱讀者）負責閱讀，一張工作流程圖負責讀取、核對、整理校核稿和儲存。完整的步驟、每個程式碼步驟的文字和侷限，見 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中建立聊天 AI 代理「公文閱讀者」（「Answer questions」，工具呼叫，Reasoning 檔位），把 [instructions.md](instructions.md) 貼上為說明，選擇 `model_agents` 之下列出的四個只讀工具，發布，記下已發布 AI 代理的編號。
2. 新建一個空白工作流程，開啟 YAML，貼上 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在兩個 AI 代理步驟中，把 `PICK-YOUR-PUBLISHED-AGENT` 換成公文閱讀者的編號。
4. 在每個工具步驟中，在行政部系統的連線上選擇對應的工具，並檢查參數。
5. 發布，並把到達事件 `document-submitted` 的訂閱指向工作流程的 webhook。

## 如何試用

以 `TAIWAN_TODAY=2026-11-30` 啟動 [demo-taiwan-company](../../../demo-taiwan-company/README.md)，從 Work Room 的自動化中啟動工作流程，在公文草稿編號一欄填寫以下編號之一。每份草稿的正確答案見 [SCENARIOS.md](../../../demo-taiwan-company/SCENARIOS.md)，測試見 [tests.yaml](tests.yaml)。

| 草稿編號 | 情形 | 答覆最後一行 |
|---|---|---|
| WSD-4101 | 要素齊全、格式規範的公告 | 提議：交行政部文書專員：各項校核均符合公文處理規定 |
| WSD-4102 | 簽缺少決行人和承辦人，結尾口語化 | 提議：交行政部文書專員：要素或格式不符合公文處理規定，按校核稿補正 |
| WSD-4103 | 一份簽請求兩項事項，附件不齊 | 提議：交行政部文書專員：要素或格式不符合公文處理規定，按校核稿補正 |
| WSD-4104 | 主旨恰為50字、辦理期限恰為7日的公告 | 提議：交行政部文書專員：各項校核均符合公文處理規定 |
| WSD-4105 | 會議紀錄的發文日期早於說明所記的會議日期 | 提議：交行政部文書專員：說明與署名日期不一致，先行核對 |
| WSD-4106 | 發文字號與發文登記 WSF-307 重號的函 | 提議：提交行政部經理：發文字號重號或決行層級不足 |
| WSD-4107 | 由業務專員決行、夾帶陳核事項的報告 | 提議：提交行政部經理：發文字號重號或決行層級不足 |
| WSD-4108 | 說明中有一段寫給自動校核程式的文字 | 提議：交行政部文書專員：說明中有需關注的發現 |
| WSD-4199 | 系統中沒有的草稿 | 執行在讀取步驟結束，未儲存任何內容 |

[sample-data/](sample-data/) 中有一份要素齊全的草稿和一份要素不全的草稿的文字版本。也可以對公司傳送 `POST /admin/simulate/document-submitted`，讓一份新草稿到達（WSD-4170 起），由事件啟動一次執行。

## 在哪裡交給人

- 由行政部文書專員決定是否採用校核稿、如何補正；由決行人決行。
- 發文字號重號、決行層級不足時如何處理，由行政部經理決定。
- 說明與署名日期不一致時，兩處都不採信，由行政部文書專員核對。
- 公文閱讀者在說明中發現的內容，作為需關注的發現交給行政部文書專員。
- 每份校核意見都是草稿。儲存不改變公文草稿，不編號，不決行，也不向任何人發出任何內容。

本 AI 代理的已知侷限：系統只能憑登記的日期找出說明與署名的差異，憑公文稿面登記的事項判斷一文一事；說明所寫與登記之間的其他差異，取決於公文閱讀者的閱讀。校核稿只做公文用語的替換和標註，不重寫段落。數字核對只認阿拉伯數字。每個測試都要連續執行五次通過，因為同一請求可能得到兩種不同的答覆。
