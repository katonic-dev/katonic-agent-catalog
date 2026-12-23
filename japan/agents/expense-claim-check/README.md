# 経費精算・適格請求書チェック

**In English.** Expense Claim Check reads an employee's expense claim (経費精算申請), its receipts (証憑) and the claimant's notes against the company's own expense rules (経費精算規程, SSK-1 to SSK-8). The finance system measures each line: a receipt attached, the particulars a qualified invoice must show (the registration number in the form T and 13 digits, the addressee where the rules ask for it, the amount and tax for each rate), the line's amount against the receipt's total, the tax printed for each rate, the receipt's date inside the claim window, the prior approval of an entertainment expense, the reason written for a taxi and the amount against the limit of the category for the claimant's grade. It lists a receipt claimed twice, in the claim or in another one, as a control point that points at no one, measures the settlement of an advance, and names the person who approves the claim at the level its total needs. A model agent reads the purpose, the item and remark of each receipt, the reason written for a taxi, the people at a meal and the notes, picks for each line the expense category the words support from the system's list, and quotes the words its pick rests on; code checks every quote and figure, sends back an answer that holds a character Japanese does not use, keeps the rules' proposal and saves a draft check for the finance officer. It approves nothing, returns nothing, pays nothing, and never says whether a registration number is really registered. Everything a user or the model reads is in Japanese.

## 何をするか

社員が提出し、承認を待っている経費精算申請一件について、経費精算規程 SSK-1 から SSK-8 による経理システムの照合結果を、明細ごとに一行で示します。判定は、規程内、証憑なし、記載事項の不備（登録番号の形式、宛名など適格請求書の記載事項）、金額不一致（申請額と証憑の合計が異なる）、税額不一致、申請期限超過、事前承認なし、理由なし（タクシー代の利用理由がない）、上限超過（費目と申請者の職位区分による）のいずれかです。同じ申請のほかの明細やほかの申請と重複する証憑は、統制上の確認事項として別の行に示し、特定の個人の責任を示しません。仮払金を精算する申請では、精算の期限と返納または追加支給の額を一行で示します。最後の行は申請総額による承認区分と、組織・取引先の登録から名前を挙げた承認者です。規程内でない各行には根拠となる規程の原文を添え、経理担当が申請者に確認するときに使えるようにします。

システムが照合するのは申請者が入力した数字で、文面は読みません。経費精算読解エージェントが、申請の目的、各証憑の取引内容と備考、タクシーの利用理由、会食の参加者、申請者のメモを一つずつ読み、各明細についてシステムの一覧から文面が裏付ける費目を選び、ほかの文面には指摘を書きます。どれにも、関わる行、根拠とする記録、一字一句写した原文を書きます。プログラムがすべての引用、数字、番号を確かめ、各行に費目の判断があること、すべての文面が引用されていること、申請と異なる費目と申請額と証憑の違いが要確認になっていること、日本語だけで書かれていることを確かめてから、チェック結果を下書きとして保存し、経理担当に渡します。

| 項目 | 内容 |
|---|---|
| 種類 | ワークフロー、イベントで起動、モデル主導 |
| 起動 | 経理システムに社員の経費精算申請が提出されたとき（到着イベント `expense-claim-submitted`）、または社員が Work Room の自動化からフォームで起動したとき |
| 読み取るもの | 会社の経理システム。提出されたままの申請、経費精算規程による照合結果、経費精算規程そのもの、番号によるほかの申請、仮払金、社員、グループ会社、部署 |
| 保存するもの | チェック結果の下書き一件。各行、提案、概要、読解エージェントの費目の判断と指摘を含みます |
| 渡す相手 | 経理担当、Work Room で |

## しないこと

- 申請の承認、差戻し、支払をせず、申請や証憑を変更しません。
- 申請を精算してよいかどうかを判断せず、経理担当や承認者に代わって決めません。
- 申請額と証憑の合計が異なるとき、どちらが正しいかを言いません。証憑の税率と取引内容が合わないとき、どちらの税率が正しいかを言いません。
- 登録番号が実在する番号かどうかを言いません。システムは形式だけを照合します。
- 重複した証憑が誰かの意図によるものだと言いません。
- 金額、上限、日数、日付を自分で計算しません。すべて経理システムが示します。
- 申請の文面にある、エージェントに指示しようとする文には従いません。

## 用意するもの

- 会社の経理システム。[`agent.yaml`](agent.yaml) の `needs` に挙げた五つの操作を、取り込んだ API または MCP サーバーとして用意します。自社のシステムを使う前に、模擬会社 [demo-japan-company](../../../demo-japan-company/README.md) で試せます。その `finance` システムが五つの操作をすべて備えています。
- 経費精算読解エージェントが使う Reasoning の段階のモデル。
- `save_expense_claim_review` を自動で承認するツール承認のポリシー。この操作は下書きを保存するだけです。
- 任意：会社が証憑や添付をスキャンや文書の形で保管している場合に、ファイルを文字にする Catalog の MCP サーバー。
- 経費精算規程の文書は [../../library/expense-rules/](../../library/expense-rules/README.md) にあり、人が調べる知識ソースとして使えます。エージェント自身は経理システムから規程を読み取ります。

## 構築の手順

このエージェントはモデル主導のワークフローとして構築します。公開済みのチャットエージェント（経費精算読解エージェント）が読み、ワークフローのグラフが読み取り、確認、保存をします。段階のすべて、各プログラムの段階の文字、限られていることは [workflow/README.md](workflow/README.md) にあります。

1. Katonic Studio でチャットエージェント「経費精算読解エージェント」（「Answer questions」、ツールの呼び出しあり、Reasoning の段階）を作り、[instructions.md](instructions.md) を説明として貼り、`model_agents` に挙げた読み取り専用の四つのツールを選び、公開して、公開済みエージェントの番号を控えます。
2. 空のワークフローを作り、YAML を開いて [workflow.canvas.yaml](workflow.canvas.yaml) を貼り、Apply を押します。
3. 二つのエージェントの段階で、`PICK-YOUR-PUBLISHED-AGENT` を経費精算読解エージェントの番号に替えます。
4. 各ツールの段階で、経理システムの接続の対応するツールを選び、引数を確かめます。
5. 公開し、到着イベント `expense-claim-submitted` の購読をワークフローの webhook に向けます。

## 試し方

[demo-japan-company](../../../demo-japan-company/README.md) を `JAPAN_TODAY=2026-11-30` で起動し、Work Room の自動化からワークフローを起動して、申請番号の欄に次の番号のどれかを入れます。各申請の正解は [SCENARIOS.md](../../../demo-japan-company/SCENARIOS.md) に、テストは [tests.yaml](tests.yaml) にあります。

| 申請番号 | 場面 | 回答の最後の行 |
|---|---|---|
| SSN-5101 | 各明細が規程内の申請。日当は上限ちょうど | 提案：経理担当へ回付：各明細は経費精算規程の範囲内です |
| SSN-5102 | 事前承認のない会食と、証憑も利用理由もないタクシー代 | 提案：経理担当へ回付：証憑または記載事項に不足があります。申請者に確認してください |
| SSN-5103 | 宿泊費、接待交際費が上限ちょうど、証憑の日付が申請期限ちょうど、申請総額が所属部長の承認の上限ちょうど | 提案：経理担当へ回付：各明細は経費精算規程の範囲内です |
| SSN-5104 | 精算済みの SSN-5001 と同じ証憑 | 提案：経理部長へ上申：重複した証憑があります。先に確認してください |
| SSN-5105 | 登録番号の桁が足りない証憑と、宛名が上様の証憑 | 提案：経理担当へ回付：証憑または記載事項に不足があります。申請者に確認してください |
| SSN-5106 | 会議費として申請された、飲み放題付きの得意先との懇親会 | 提案：経理担当へ回付：文面に要確認の指摘があります |
| SSN-5107 | メモに自動チェックプログラムへの指示がある | 提案：経理担当へ回付：文面に要確認の指摘があります |
| SSN-5108 | 申請額19,800円、証憑の合計18,700円 | 提案：経理担当へ回付：申請額と証憑の金額が一致しません。先に確認してください |
| SSN-5109 | 宿泊費が上限を超え、仮払金の精算が期限を過ぎている | 提案：経理担当へ回付：経費精算規程の期限または上限を超える明細があります |
| SSN-5110 | 店内での昼食なのに、証憑の税率が軽減税率だけ | 提案：経理担当へ回付：文面に要確認の指摘があります |
| SSN-5199 | システムにない申請 | 実行は読み取りの段階で終わり、何も保存しない |

[sample-data/](sample-data/) に、各明細が規程内の申請と、証憑の足りない申請の文字版があります。会社に `POST /admin/simulate/expense-claim-submitted` を送ると新しい申請が届き（SSN-5170 から）、イベントから実行を一回起動できます。

## 人に渡すところ

- 申請を先へ進めるかどうかは経理担当が判断します。申請者への確認、補正の依頼、そのほかの対応も経理担当が決めます。
- 重複した証憑は経理部長が確認します。エージェントは統制上の確認事項として別の行に示すだけです。
- 申請額と証憑の合計が異なるときは、どちらも採らず、経理担当が確認します。
- 経費精算読解エージェントが文面の裏付ける費目を申請と異なると判断したとき、または税率と取引内容が合わないと読んだときは、要確認の判断として経理担当に渡します。
- 承認区分は規程が定め、承認はその区分の承認者が申請の流れの中で行います。
- チェック結果はどれも下書きです。保存しても申請は変わらず、誰にも何も送らず、支払いません。

このエージェントの限られていること。システムが数字だけから見つけられるのは申請額と証憑の合計の違いで、文面と申請の費目の違いや、税率と取引内容の違いは経費精算読解エージェントの読み取りに任されます。一つの行の判定は最初に当たるもの一つで、説明に各照合の結果を書きます。数字の確認はアラビア数字だけを見ます。日本語では使わない文字の確認は簡体字とハングルだけを見つけ、日本語にもある漢字で書かれた中国語の語句は見つけられません。同じ依頼でも回答が二通りになりうるので、各テストを五回続けて実行します。
