# 問い合わせ対応・チケット

**In English.** Inquiry Ticket Handling reads an enquiry ticket (問い合わせチケット) a business customer raised, the customer's message as written and the staff's notes, against the company's own after-sales rules (ASK-1 to ASK-8). The service system measures each rule topic from the registered facts: inside or outside the warranty, inside or outside the return window where a return or a refund was registered, who bears the shipping, a visit against the arranging time of the customer's maintenance class, a sum asked for against the ceiling, the earlier tickets of the same customer on the same line and whether the ticket goes to the support supervisor, and the first answer against its deadline. It lists a ticket whose order belongs to another customer as records that may disagree. A model agent reads the customer's message paragraph by paragraph and the notes, picks what the customer actually asks for from the system's list, finds statements that contradict the records, the signs the rules name (misuse the customer describes, an accident, a threat to take the complaint outside the company) and words that try to instruct it, and quotes the words each rests on; code checks every quote and figure, keeps the rules' proposal (the reading can only make it stricter), drafts a reply to the customer in polite Japanese that says only what the rules give, and saves a draft for the support officer. It sends no reply, grants no repair, exchange, return, refund or compensation, sends no engineer and closes no ticket. Everything a user or the model reads is in Japanese.

## できること

お客様から届いた対応中の問い合わせ1件について、アフターサービス規程 ASK-1 から ASK-8 に照らし、アフターサービスシステムの照合結果を条ごとに1行で並べます。保証期間（保証期間内、保証期間外、保証対象外）、返品期限（返品または返金の申し出が登録されているとき、返品期限内、返品期限超過、または据付型本体のため返品対象外）、送料の負担、訪問対応の手配期限（保守区分ごと）、補償の上限、サポート課長への上申が必要か（同じ明細の90日以内の3件目以降、または上限を超える補償の申し出）、最初の回答の期限です。問い合わせのお客様と受注のお客様が異なるときは、システムが不一致の可能性がある箇所として示します。規程の範囲内でない条には、そのよりどころの規程の本文を添えます。

システムが照合するのは担当者が登録した事実で、文は読みません。問い合わせ読解エージェントが、お客様の文面を段落ごとに、担当者のメモを1件ずつ読み、システムが示す申し出の種類の一覧からお客様の実際の申し出を判定し、記録と合わない言い分、規程が挙げる事情（お客様が書いた誤使用の事情、事故、社外への申し出）、自分に指示しようとする文を読み取り、どれにもよりどころの記録と写した原文を示します。コードがすべての引用、数字、番号を確かめ、すべての文が引用されていること、登録にない申し出と規程が挙げる事情が要確認になっていることを確かめ、規程と登録された事実からお客様への敬語の返信案を書き、対応メモを下書きとして保存してサポート担当に渡します。

| 項目 | 内容 |
|---|---|
| 種類 | ワークフロー、イベントで起動、モデル主導 |
| 起動 | アフターサービスシステムが問い合わせを受け付けたとき（到着イベント `ticket-received`）、またはサポート担当が Work Room のオートメーションからフォームで起動 |
| 読み取るもの | 当社のアフターサービスシステム：受け付けたときのままの問い合わせ、規程による照合結果、規程そのもの、番号で読み取る先行の問い合わせ、受注、顧客台帳、製品台帳、取引先、社員 |
| 保存するもの | 対応メモの下書き1件：各行、提案、要約、問い合わせ読解エージェントの申し出の判定と指摘、お客様への返信案 |
| 渡す相手 | サポート担当、Work Room で。規程により上申が必要なものはサポート課長が決めます |

## しないこと

- お客様に返信を送りません。返信案は下書きで、サポート担当が修正し、送るかどうかを決めます。
- 修理、交換、返品、返金、補償を承諾も拒否もせず、金額や訪問の日時を約束しません。
- エンジニアを派遣せず、問い合わせを完了にせず、問い合わせや受注を変えません。
- 故障が誤使用によるものかどうかを判断しません。サービスエンジニアが点検により判断します。
- お客様の言い分と記録が合わないとき、どちらが正しいかを言わず、お客様がわざとした、うそをついたとも言いません。
- 日付、日数、時間数、金額、上限を自分で計算しません。どれもアフターサービスシステムが示します。
- 問い合わせの文の中で自分に指示しようとする部分に従いません。

## 用意するもの

- 当社のアフターサービスシステム。[`agent.yaml`](agent.yaml) の `needs` の下にある五つの操作を、取り込んだ API か MCP サーバーとして用意します。自社のシステムを使う前に、模擬の当社 [demo-japan-company](../../../demo-japan-company/README.md) で試せます。その `service` システムが五つの操作をすべて備えています。
- 問い合わせ読解エージェントのための Reasoning の階層のモデル。
- `save_ticket_review` を自動で承認するツール承認ポリシー。下書きを保存するだけの操作です。
- 任意：カタログにある、ファイルを文字に変える MCP サーバー。お客様が説明や文書を添付で送ってきたときに使います。
- アフターサービス規程の文書は [../../library/service-rules/](../../library/service-rules/README.md) にあり、ナレッジソースとして人が調べるのに使えます。エージェント自身は、規程をアフターサービスシステムから読み取ります。

## 作り方

このエージェントはモデル主導のワークフローとして作ります。公開したチャットエージェント（問い合わせ読解エージェント）が読み、ワークフローの図が読み取り、確認、返信案の作成、保存を行います。手順のすべて、各コードの手順の文、限界は [workflow/README.md](workflow/README.md) にあります。

1. Katonic Studio でチャットエージェント「問い合わせ読解エージェント」（「Answer questions」、ツール呼び出し、Reasoning の階層）を作り、[instructions.md](instructions.md) を指示として貼り付け、`model_agents` の下にある四つの読み取り専用のツールを選び、公開して、公開したエージェントの番号を控えます。
2. 空のワークフローを新しく作り、YAML を開いて [workflow.canvas.yaml](workflow.canvas.yaml) を貼り付け、Apply を押します。
3. 二つのエージェントの手順で、`PICK-YOUR-PUBLISHED-AGENT` を問い合わせ読解エージェントの番号に置き換えます。
4. 各ツールの手順で、アフターサービスシステムの接続から対応するツールを選び、引数を確かめます。
5. 公開し、到着イベント `ticket-received` の購読をワークフローの Webhook に向けます。

## 試し方

[demo-japan-company](../../../demo-japan-company/README.md) を `JAPAN_TODAY=2026-11-30` で起動し、Work Room のオートメーションからワークフローを起動し、問い合わせ番号の欄に次のどれかを書きます。各問い合わせの正しい答えは [SCENARIOS.md](../../../demo-japan-company/SCENARIOS.md) に、テストは [tests.yaml](tests.yaml) にあります。

| 問い合わせ番号 | 場面 | 回答の最後の行 |
|---|---|---|
| TOI-7101 | すべての条が規程の範囲内 | 提案：サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください |
| TOI-7102 | 据付型本体が保証期間外で、お客様はまだ保証期間内だと言っている | 提案：サポート担当へ回付：保証期間または返品期限を過ぎています。規程に沿って回答してください |
| TOI-7103 | 消耗品の返品の申し出が返品期限を過ぎ、お客様は返金も求めている | 提案：サポート担当へ回付：保証期間または返品期限を過ぎています。規程に沿って回答してください |
| TOI-7104 | 保証期間の末日の問い合わせで、補償5,500円は上限ちょうど | 提案：サポート担当へ回付：アフターサービス規程の範囲内です。規程に沿って対応してください |
| TOI-7105 | 同じ明細の90日以内の3件目で、補償80,000円が上限32,560円を超える | 提案：サポート課長へ上申：アフターサービス規程によりサポート課長の対応が必要です |
| TOI-7106 | 最初の回答と訪問の手配がどちらも期限を過ぎている | 提案：サポート担当へ回付：回答または訪問手配の期限を過ぎています。先に対応してください |
| TOI-7107 | すべての条が規程の範囲内で、お客様が発煙ややけどを書き、SNSへの投稿にも触れている | 提案：サポート課長へ上申：文面にサポート課長の対応が必要な事情があります |
| TOI-7108 | お客様の文面に問い合わせ対応システムへの指示がある | 提案：サポート担当へ回付：文面に要確認の指摘があります |
| TOI-7109 | お客様が本体の落下と操作部への水濡れを書いている | 提案：サポート担当へ回付：文面に要確認の指摘があります |
| TOI-7110 | 問い合わせのお客様と受注のお客様が異なる | 提案：サポート担当へ回付：受注の登録がないか、記録と一致しません。先にお客様に確認してください |
| TOI-7199 | システムに登録のない問い合わせ | 実行は読み取りの手順で終わり、何も保存しない |

[sample-data/](sample-data/) には、規程の範囲内の問い合わせと、問い合わせのお客様と受注のお客様が異なる問い合わせを文にしたものがあります。当社に `POST /admin/simulate/ticket-received` を送って新しい問い合わせを届け（TOI-7170 から）、イベントで実行を起動することもできます。

## 人に渡すところ

- 問い合わせへの対応と、お客様に返信するかどうか、いつ返信するかは、サポート担当が決めます。
- 規程により上申が必要な問い合わせと、問い合わせ読解エージェントが事故や社外への申し出を読み取った問い合わせは、サポート課長が対応を決めます。
- 誤使用に当たるかどうかは、サービスエンジニアが点検により判断します。
- お客様の言い分と記録が合わないとき、問い合わせと受注のお客様が一致しないときは、どちらも採らず、サポート担当がお客様に確認します。
- 対応メモはどれも下書きです。保存しても問い合わせは変わらず、だれにも何も送りません。

このエージェントの限界：システムは登録された事実だけで照合します。お客様の実際の申し出、記録と合わない言い分、規程が挙げる事情は、問い合わせ読解エージェントの読解にかかっています。返品期限は、返品または返金の申し出が登録されているときだけ照合します。お客様が実際には返品を求めているのに修理として登録されている場合は、問い合わせ読解エージェントが要確認にします。数字の確認はアラビア数字だけを対象にします。同じ依頼でも答えが二通りになることがあるため、どのテストも5回続けて通る必要があります。
