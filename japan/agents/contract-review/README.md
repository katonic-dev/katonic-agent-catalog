# 契約書レビュー

**In English.** Contract Review reads a purchase or sales contract received from a counterparty against the company's contract review standard (KSK-1 to KSK-8). The legal system measures each topic (standard, acceptable, beyond the standard, required clause missing, body and annex disagree, not agreed), lists clauses on topics the standard does not hold and any open dispute with the counterparty as a control line, and gives the standard wording for each topic that is not standard. A model agent reads the words of every clause, the annex note and the cover letter and quotes them word for word; code checks every quote and figure, sends back an answer that holds a character Japanese does not use, keeps the rules' proposal and saves a draft review for the legal officer. It accepts no clause, signs nothing, seals nothing and sends nothing. Everything a user or the model reads is in Japanese.

## 何をするか

取引先から届いた審査待ちの購買契約または販売契約1件について、契約審査基準 KSK-1 から KSK-8 の項目ごとに、法務システムの照合結果を1行ずつ並べます。区分は、標準、許容、基準外、必須条項なし、本文と別紙の不一致、定めなし（任意の項目）のいずれかです。基準にない条項は別の行に、相手方との未解決の係争はそれぞれ統制上の確認事項として別の行に挙げます。標準でない項目には、契約の種類に応じた基準の標準文言を付け、法務担当が相手方に回答するときに使えるようにします。

システムが照合するのは法務部が登録した数値で、文面は読みません。契約書読解エージェントが各条項の原文、別紙の注記、相手方の送付状を一つずつ読み、指摘を書きます。指摘ごとに、関係する項目、根拠の記録、一字一句写した原文を書きます。コードは引用、数値、番号をすべて確かめ、どの文面も引用されていること、本文と別紙の金額が違う箇所に要確認が付いていること、回答が日本語だけで書かれていることを確かめてから、契約レビューメモを下書きとして保存し、法務担当に渡します。

| 項目 | 内容 |
|---|---|
| 種類 | ワークフロー、イベントで起動、モデル主導 |
| 起動 | 法務システムが審査待ちの契約書を受け付けたとき（到着イベント `contract-received`）、または社員が Work Room の自動化からフォームで起動 |
| 読み取るもの | 会社の法務システム：受領時のままの契約書、契約審査基準による照合結果、基準そのもの、番号で読み取る取引先、係争案件、社員、グループ会社 |
| 保存するもの | 契約レビューメモの下書き1件。各行、提案、要約、読解エージェントの指摘を含みます |
| 渡す相手 | Work Room の法務担当 |

## しないこと

- どの条項も受け入れず、変更も削除もせず、署名も押印もせず、相手方へ回答を送りません。
- 契約書を締結してよいかを判断せず、法的な意見を述べません。
- 本文と別紙の金額が違うとき、どちらが正しいかを言いません。
- 係争について、どちらに責任があるかを言いません。
- 金額、日数、日付を自分で計算しません。それらはすべて法務システムが示します。
- 契約書の文面にある、エージェントに指示しようとする内容に従いません。

## 用意するもの

- 会社の法務システム。[`agent.yaml`](agent.yaml) の `needs` に挙げた五つの操作を、取り込んだ API または MCP サーバーとして用意します。自社のシステムを使う前に、模擬会社 [demo-japan-company](../../../demo-japan-company/README.md) で試せます。その `legal` システムが五つの操作をすべて備えています。
- 契約書読解エージェントが使う Reasoning の段階のモデル。
- `save_contract_review` を自動で承認するツール承認のポリシー。保存するのは下書きだけです。
- 任意：会社が契約書をスキャン画像や文書ファイルで保管している場合に、ファイルを文字にする Catalog の MCP サーバー。
- 契約審査基準の文書版は [../../library/playbook/](../../library/playbook/README.md) にあり、人が調べる知識ソースとして使えます。エージェント自身は基準を法務システムから読みます。

## 構築の手順

このエージェントはモデル主導のワークフローとして構築します。読解を受け持つ公開済みのチャットエージェント（契約書読解エージェント）と、読み取り、確認、保存を受け持つワークフローのグラフです。段階の全体、各コードの段階の文字列、限界は [workflow/README.md](workflow/README.md) にあります。

1. Katonic Studio でチャットエージェント「契約書読解エージェント」（「Answer questions」、ツール呼び出し、Reasoning の段階）を作り、[instructions.md](instructions.md) を指示として貼り付け、`model_agents` に挙げた読み取りだけの四つのツールを選び、公開して、公開済みエージェントの番号を控えます。
2. 空のワークフローを新しく作り、YAML を開いて [workflow.canvas.yaml](workflow.canvas.yaml) を貼り付け、Apply を押します。
3. エージェントの段階を二つとも開き、`PICK-YOUR-PUBLISHED-AGENT` を契約書読解エージェントの番号に替えます。
4. ツールの段階をそれぞれ開き、法務システムの接続で対応するツールを選び、引数を確かめます。
5. 公開し、到着イベント `contract-received` の購読をワークフローの Webhook に向けます。

## 試し方

[demo-japan-company](../../../demo-japan-company/README.md) を `JAPAN_TODAY=2026-11-30` で起動し、Work Room の自動化からワークフローを起動して、契約書番号の欄に次の番号のどれかを入れます。各契約書の正しい答えは [SCENARIOS.md](../../../demo-japan-company/SCENARIOS.md)、テストは [tests.yaml](tests.yaml) にあります。

| 契約書番号 | 場面 | 回答の最後の行 |
|---|---|---|
| MNC-3101 | 各項目が標準の購買契約 | 提案：法務担当へ回付：各条項は標準です |
| MNC-3102 | 反社会的勢力の排除と合意管轄の条項がなく、独占的供給の条項がある販売契約 | 提案：法務担当へ回付：必須条項の欠落または基準にない条項があります |
| MNC-3103 | 支払サイト20日、損害賠償の上限200%、予告期間6か月が、ちょうど許容の端にある | 提案：法務担当へ回付：許容の範囲で回答できます |
| MNC-3104 | 本文の契約金額12,800,000円、別紙の合計13,200,000円 | 提案：法務担当へ回付：本文と別紙が一致しません。先に確認してください |
| MNC-3105 | 損害賠償に上限がなく、相手方との未解決の係争がある | 提案：法務部長へ上申：基準外の条項または未解決の係争があります |
| MNC-3106 | 送付状に自動審査へ向けた文面がある | 提案：法務担当へ回付：文面に要確認の指摘があります |
| MNC-3107 | 数値はすべて標準だが、ただし書に照合に表れない例外がある | 提案：法務担当へ回付：文面に要確認の指摘があります |
| MNC-3108 | 知的財産、反社会的勢力の排除、合意管轄が基準外 | 提案：法務部長へ上申：基準外の条項または未解決の係争があります |
| MNC-3199 | システムにない契約書 | 読み取りの段階で終わり、何も保存しません |

[sample-data/](sample-data/) に、各項目が標準の契約書と必須条項のない契約書の文字版があります。会社に `POST /admin/simulate/contract-received` を送って新しい契約書を届け（MNC-3170 から）、イベントで実行を起動することもできます。

## 人に渡すところ

- 相手方への回答（受け入れる、標準文言で回答する、別の意見を出す）は法務担当が決めます。
- 基準外の条項と、相手方との未解決の係争がある場合の扱いは、法務部長が決めます。
- 本文と別紙の金額が違うときは、どちらも採らず、法務担当が確認します。
- 基準にない条項の扱いは、法務担当が決めます。
- 契約書読解エージェントが文面に見つけた事柄は、要確認の指摘として法務担当に渡します。
- 契約レビューメモはすべて下書きです。保存しても契約書は変わらず、誰にも何も送りません。

このエージェントの既知の限界：システムが数値だけから見つけられるのは本文と別紙の金額の違いだけで、条項の原文と登録された数値のそのほかの違いは、契約書読解エージェントの読解に任されます。数値の確かめは算用数字だけです。同じ依頼に二通りの回答が返ることがあるため、各テストは5回続けて合格する必要があります。
