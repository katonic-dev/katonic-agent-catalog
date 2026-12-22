# 公司規章問答

**In English.** A conversational agent for employees of a company in Taiwan. It answers questions about the company's own three rule sets (the expense rules, the contract clause playbook and the official-document rules), only from the clauses it reads, with the clause id after every statement. It reads no single claim, contract or document, works out no figure, and approves, returns and changes nothing.

回答員工關於公司三份規章的問題：費用報銷辦法 FYR-1 至 FYR-7、合約條款手冊 HYR-1 至 HYR-8、公文處理規定 WSR-1 至 WSR-8 及公文用語。每個答覆只依據讀到的條文，每句話後面附上條文編號。

| | |
|---|---|
| 類型和形式 | 對話式，回答問題 |
| 由什麼啟動 | 員工提出的一個問題 |
| 人在哪裡使用 | Work Room 的對話 |
| 讀取 | 公司的三份規章：費用報銷辦法、合約條款手冊、公文處理規定及公文用語 |
| 變更 | 無。不儲存任何內容，三個操作都只讀取 |

## 規章從哪裡來

公司通常把規章存成文件，這個 AI 代理會依據知識來源中的文件回答。這裡由模擬公司的財務、法務和行政部系統各自以編號記錄的形式提供自己的規章，好讓 AI 代理在連接任何文件系統之前就能試用。兩種情況下規則相同：只依據提到所問之事的條文回答，附上條文編號，規章沒有規定就不補充。相同的文字也存放在 [`taiwan/library/`](../../library/) 中。

## 它做什麼

- 每個問題都先讀取相關的規章；一個問題涉及兩份規章，就兩份都讀。
- 答覆的第一行是狀態，單獨成行：`依公司規章回答。`、`公司規章只回答了一部分。`或`公司規章沒有規定。`
- 以一到四句話回答所問的事，每句話附條文編號，例如`（FYR-5）`；最後一行以`依據：`列出用到的編號。
- 只回答所問的事：問住宿費的限額，不主動列出其他費用的限額；問一般職員，不給主管級的數字。
- 數字恰在界限上時，照條文說明它落在哪一邊。
- 沿用前一個問題的主題回答追問，例如問過住宿費之後的「如果是主管級呢？」。
- 規章沒有提到所問的事時如實說明，不給出任何作為答案的數字。

## 它不做什麼

- 查閱任何一份報銷單、合約或公文，或談論它的進度。報銷單洽財務專員，合約洽法務專員，公文洽行政部文書專員。
- 核准、退回、修改或送出任何內容。
- 計算。金額、天數和層級都是條文自己的，合計和乘積由提問者計算。
- 依一般常識、其他公司的做法或「通常」的情況回答。
- 解釋法律，或評論規章是否合理。
- 保證上述拒絕一定發生。拒絕談論個別記錄和拒絕核准是給模型的說明，不是控制。真正的控制是：AI 代理沒有任何讀取報銷單、合約或公文的操作，也沒有任何會變更內容的操作。在依賴它之前，請在您自己的模型上執行測試。

## 試用

1. 連接模擬公司的財務、法務和行政部系統（見 [`demo-taiwan-company/`](../../../demo-taiwan-company/README.md)）。
2. 以 [`instructions.md`](instructions.md) 建立一個對話式 AI 代理，配置三個讀取規章的操作。
3. 依 [`tests.yaml`](tests.yaml) 逐一提問，每個測試連續執行五次。

與本包其他三個 AI 代理的關係：它們各自審閱一份合約、一份報銷單或一份公文，並把草稿交給負責的專員；這個 AI 代理只回答規章本身說了什麼。
