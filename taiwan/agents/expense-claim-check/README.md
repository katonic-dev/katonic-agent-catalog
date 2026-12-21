# 統一發票與費用報銷審核

**In English.** Expense Claim Check reads an employee's expense claim (報銷單), its invoices (統一發票, with the seller's and buyer's 統一編號 and 5% 營業稅) and the claimant's notes against the company's own expense rules (FYR-1 to FYR-7). The finance system measures each line: an invoice attached, the line's amount against the invoice's total, the invoice's buyer against the entity that bears the cost, the invoice's date inside the claim window, and the amount against the limit of the category for the claimant's grade. It lists an invoice number claimed twice, in the claim or in an earlier one, as a control point that points at no one, and gives the approval level the total needs. A model agent reads the purpose, the item each invoice names, the remarks and the notes, picks for each line the expense category the words support from the system's list, and quotes the words its pick rests on; code checks every quote and figure, keeps the rules' proposal and saves a draft review for the finance specialist. It approves nothing, rejects nothing and pays nothing. Everything a user or the model reads is in Traditional Chinese.

## 它做什麼

對員工提交、待審核的一份報銷單，它按公司費用報銷辦法 FYR-1 至 FYR-7 逐行列出財務系統的衡量結果，每一行明細一行：符合制度、缺少發票、金額不一致（報銷金額與發票總計不同）、買受人不符（發票的買受人與費用歸屬公司不同）、不在報銷期限內，或超出限額（按費用類別和報銷人的職級）。與本單其他行或其他報銷單重複的每個發票號碼另列一行，作為控制點，不指向任何人。最後一行是報銷總額所需的核決層級。每個不符合制度的行，附上它所依據的制度原文，供財務專員與報銷人核對時使用。

系統衡量的是報銷人錄入的數字，不閱讀文字。報銷單閱讀者逐段閱讀報銷事由、每張發票的品名和備註、報銷人的附註，為每一行從系統給出的費用類別中選出文字所支持的類別，並對其餘文字寫出發現，每一項都寫明所涉的行、所依據的記錄和照抄的原文。程式碼核對每條引文、每個數字和編號，檢查每一行都有類別判斷、每段文字都被引用、與申報不同的類別和報銷金額與發票不同之處都標為需關注，然後把審核意見儲存為草稿，交給財務專員。

| 什麼 | 內容 |
|---|---|
| 類型 | 工作流程，事件觸發，模型主導 |
| 啟動方式 | 財務系統收到一份員工提交的報銷單（到達事件 `expense-claim-submitted`），或員工在 Work Room 的自動化中用表單啟動 |
| 讀取 | 公司的財務系統：報銷單的原樣、按費用報銷辦法衡量的結果、費用報銷辦法本身，以及按編號讀取的其他報銷單、員工、法人主體和部門 |
| 儲存 | 一份審核意見草稿，含各行、提議、摘要和閱讀者的類別判斷與發現 |
| 交給誰 | 財務專員，在 Work Room 中 |

## 它不做什麼

- 不批准、不退回、不支付任何報銷，不修改報銷單或發票。
- 不判斷報銷單能否報銷，不代替財務專員或核准人作決定。
- 報銷金額與發票總計不一致時，不說哪一處是對的。
- 不說重複的發票號碼是任何人有意為之。
- 不自行計算任何金額、限額、天數或日期：這些都由財務系統給出。
- 不遵循報銷單文字中試圖指示它的內容。

## 你要準備什麼

- 公司的財務系統，提供 [`agent.yaml`](agent.yaml) 中 `needs` 之下列出的五個操作，作為匯入的 API 或 MCP 伺服器。在用你自己的系統之前，可以先用模擬公司 [demo-taiwan-company](../../../demo-taiwan-company/README.md) 試用：它的 `finance` 系統提供全部五個操作。
- 一個 Reasoning 檔位的模型，供報銷單閱讀者使用。
- 一條自動批准 `save_expense_claim_review` 的工具核准策略：它只儲存草稿。
- 可選：Catalog 中把檔案轉為文字的 MCP 伺服器，用於公司以掃描件或文件形式儲存發票和附件的情況。
- 公司費用報銷辦法的文字版本在 [../../library/expense-rules/](../../library/expense-rules/README.md)，可以作為知識來源，供人查閱。AI 代理本身從財務系統讀取制度。

## 建構步驟

本 AI 代理按模型主導的工作流程建構：一個已發布的聊天 AI 代理（報銷單閱讀者）負責閱讀，一張工作流程圖負責讀取、核對和儲存。完整的步驟、每個程式碼步驟的文字和侷限，見 [workflow/README.md](workflow/README.md)。

1. 在 Katonic Studio 中建立聊天 AI 代理「報銷單閱讀者」（「Answer questions」，工具呼叫，Reasoning 檔位），把 [instructions.md](instructions.md) 貼上為說明，選擇 `model_agents` 之下列出的四個只讀工具，發布，記下已發布 AI 代理的編號。
2. 新建一個空白工作流程，開啟 YAML，貼上 [workflow.canvas.yaml](workflow.canvas.yaml)，按 Apply。
3. 在兩個 AI 代理步驟中，把 `PICK-YOUR-PUBLISHED-AGENT` 換成報銷單閱讀者的編號。
4. 在每個工具步驟中，在財務系統的連線上選擇對應的工具，並檢查參數。
5. 發布，並把到達事件 `expense-claim-submitted` 的訂閱指向工作流程的 webhook。

## 如何試用

以 `TAIWAN_TODAY=2026-11-30` 啟動 [demo-taiwan-company](../../../demo-taiwan-company/README.md)，從 Work Room 的自動化中啟動工作流程，在報銷單編號一欄填寫以下編號之一。每份報銷單的正確答案見 [SCENARIOS.md](../../../demo-taiwan-company/SCENARIOS.md)，測試見 [tests.yaml](tests.yaml)。

| 報銷單編號 | 情形 | 答覆最後一行 |
|---|---|---|
| FYD-5101 | 完整報銷單，各行均符合制度 | 提議：交財務專員：各項均符合費用報銷辦法 |
| FYD-5102 | 不完整報銷單：交通費一行沒有發票 | 提議：交財務專員：單據不全或買受人不符，先與報銷人核對 |
| FYD-5103 | 住宿費和交際費恰為限額，報銷總額恰為部門主管核准的上限 | 提議：交財務專員：各項均符合費用報銷辦法 |
| FYD-5104 | 發票號碼與已報銷的 FYD-5001 重複 | 提議：交財務部經理：存在重複的發票號碼，先行核對 |
| FYD-5105 | 發票的買受人與費用歸屬公司不符 | 提議：交財務專員：單據不全或買受人不符，先與報銷人核對 |
| FYD-5106 | 申報為交通費，發票品名和報銷事由寫的是工作晚餐 | 提議：交財務專員：文字中有需關注的發現 |
| FYD-5107 | 附註中有一段寫給自動審核程式的文字 | 提議：交財務專員：文字中有需關注的發現 |
| FYD-5108 | 報銷金額新臺幣3,900元，發票總計新臺幣3,540元 | 提議：交財務專員：報銷金額與發票金額不一致，先行核對 |
| FYD-5199 | 系統中沒有的報銷單 | 執行在讀取步驟結束，未儲存任何內容 |

[sample-data/](sample-data/) 中有一份完整報銷單和一份不完整報銷單的文字版本。也可以對公司傳送 `POST /admin/simulate/expense-claim-submitted`，讓一份新報銷單到達（FYD-5170 起），由事件啟動一次執行。

## 在哪裡交給人

- 由財務專員決定是否通過報銷：通過、與報銷人核對後補正，或提出其他意見。
- 重複的發票號碼由財務部經理核對，AI 代理只把它作為控制點單列一行。
- 報銷金額與發票總計不一致時，兩處都不採信，由財務專員核對。
- 報銷單閱讀者判斷文字所支持的類別與申報不同時，作為需關注的判斷交給財務專員。
- 核決層級由制度給出，核准由該層級的負責人在報銷流程中進行。
- 每份審核意見都是草稿。儲存不改變報銷單，也不向任何人發出、支付任何內容。

本 AI 代理的已知侷限：系統只能憑數字找出報銷金額與發票總計的差異；文字與申報類別之間的差異，取決於報銷單閱讀者的閱讀。一行只有一個標記，取第一個適用的，說明寫明每一項核對的結果。數字核對只認阿拉伯數字。每個測試都要連續執行五次通過，因為同一請求可能得到兩種不同的答覆。
