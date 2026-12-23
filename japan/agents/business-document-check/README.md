# ビジネス文書・議事録作成

**In English.** Business Document Check reads a draft business document of the company (an external letter, an internal notice or minutes) against the company's own document rules (BSK-1 to BSK-8). The office system measures what a system can: the parts the kind must show and the attachments, the form and sequence of the document number, the honorific of the addressee, the opening and closing words and the seasonal greeting, the subject and one matter to a document, the sender's rank and the dates; a number already in the register of issued documents is a control line of its own. A model agent reads every paragraph of the body, picks from closed lists the kind the text supports, an issue for each passage and, for keigo or casual wording, a standard wording, and quotes the words; code checks every quote and figure, refuses a quote with an added space or a finding with a Chinese character, keeps the rules' proposal, builds a checked draft that changes only the words a standard wording was chosen for and marks every gap 【要記入】 or 【要確認：…】, and saves a draft check for the general affairs officer. It numbers nothing, seals nothing and sends nothing. Everything a user or the model reads is in Japanese.

## できること

各部署が総務部のチェックに提出した文書案1件（社外文書、社内文書または議事録）について、会社の文書作成規程 BSK-1 から BSK-7 で総務・文書システムが照合した結果を、項目ごとに1行で示します：構成項目と添付資料、文書番号の形式と連番、宛名と敬称、頭語・結語・時候の挨拶、件名と一件一文書、発信者の職位（議事録では確認者の職位）、日付と期限です。文書発信簿にすでに同じ文書番号がある場合は、統制上の確認事項として別の行に示し、特定の個人の責任は示しません。

システムが照合するのは文書案の項目と起案票の登録で、本文は読みません。文書読解エージェントが本文を段落ごとに読み、文書作成規程が定める一覧から、本文が示す文書の種類と各段落の指摘区分を選び、敬語の誤りとくだけた表現には標準表現を一つ選び、原文を引用します。コードは引用、数値、番号、区分、指摘区分、標準表現をすべて確かめ、本文のどの段落も引用されていること、引用に原文にない空白がないこと、回答が日本語だけで書かれていること、システムが挙げた一致しない可能性がある箇所がすべて要確認になっていることを確かめ、チェック済み案を作ります：選んだ標準表現で引用の中の言い換え前の表現だけを言い換え、欠けている項目に【要記入】、適合しない項目に【要確認：BSK-n】を付け、ほかは一字も変えません。文書チェック結果はチェック済み案とともに下書きとして保存し、総務担当に渡します。

| 項目 | 内容 |
|---|---|
| 種類 | ワークフロー、イベント起動、モデル主導 |
| 起動 | 部署が総務部に文書案を提出したとき（到着イベント `document-submitted`）、または社員が Work Room の自動化からフォームで起動 |
| 読むもの | 会社の総務・文書システム：提出時のままの文書案、文書作成規程による照合結果、規程そのものと標準表現、番号で読む文書発信簿、社員、部署 |
| 保存するもの | 文書チェック結果の下書き1件：各行、提案、概要、読解エージェントの指摘、チェック済み案 |
| 渡す相手 | 総務担当（Work Room で）。文書番号の重複と職位不足は総務部長が判断し、発信は各部署が行う |

## しないこと

- 文書番号の付与、押印、署名、発信をしません。
- 文書を発信または配布してよいかを判断しません。
- 言い換えの文を自分で書きません：文書作成規程の標準表現だけを使い、引用した原文の中だけを言い換えます。
- 議事録の作成日と会議の開催日が合わないとき、どちらが正しいかを言いません。
- 文書番号の重複や発信者の職位不足について、誰の責任かを言いません。
- 文字数、日数、日付を自分で計算しません：すべて総務・文書システムが示します。
- 本文の中でエージェントに指示しようとする文には従いません。

## 用意するもの

- 会社の総務・文書システム。[`agent.yaml`](agent.yaml) の `needs` に挙げた五つの操作を、取り込んだ API または MCP サーバーとして用意します。自社のシステムを使う前に、模擬会社 [demo-japan-company](../../../demo-japan-company/README.md) で試せます：その `office` システムが五つの操作をすべて備えています。
- 文書読解エージェントが使う Reasoning の階層のモデル。
- `save_document_check` を自動で承認する道具の承認ポリシー：保存するのは下書きだけです。
- 任意：部署が文書案をファイルで提出する場合に、ファイルを文字にする Catalog の MCP サーバー。
- 文書作成規程と標準表現の文書は [../../library/document-rules/](../../library/document-rules/README.md) にあり、人が調べるナレッジソースとして使えます。エージェント自身は総務・文書システムから規程を読みます。

## 構築の手順

このエージェントはモデル主導のワークフローとして構築します：公開済みのチャットエージェント（文書読解エージェント）が読解を受け持ち、ワークフローのグラフが読み取り、確認、チェック済み案の作成、保存を受け持ちます。手順の全体、各コードの手順の文字、限界は [workflow/README.md](workflow/README.md) にあります。

1. Katonic Studio でチャットエージェント「文書読解エージェント」（「Answer questions」、ツール呼び出し、Reasoning の階層）を作り、[instructions.md](instructions.md) を説明として貼り、`model_agents` に挙げた四つの読み取りの道具を選び、公開して、公開済みエージェントの番号を控えます。
2. 空のワークフローを作り、YAML を開いて [workflow.canvas.yaml](workflow.canvas.yaml) を貼り、Apply を押します。
3. 二つのエージェントの手順で、`PICK-YOUR-PUBLISHED-AGENT` を文書読解エージェントの番号に置き換えます。
4. 各 Tool の手順で、総務・文書システムの接続で対応する道具を選び、引数を確かめます。
5. 公開し、到着イベント `document-submitted` の購読をワークフローの webhook に向けます。

## 試し方

[demo-japan-company](../../../demo-japan-company/README.md) を `JAPAN_TODAY=2026-11-30` で起動し、Work Room の自動化からワークフローを起動して、文書案の番号の欄に次の番号のどれかを入れます。各文書案の正しい答えは [SCENARIOS.md](../../../demo-japan-company/SCENARIOS.md)、テストは [tests.yaml](tests.yaml) にあります。

| 文書案の番号 | 場合 | 返答の最後の行 |
|---|---|---|
| BSA-4101 | 各項目が適合する社外文書 | 提案：総務担当へ回付：各項目は文書作成規程に適合しています |
| BSA-4102 | 発信者と「以上」がなく、くだけた依頼がある社内文書 | 提案：総務担当へ回付：項目または書式が文書作成規程に適合していません。チェック済み案に沿って修正してください |
| BSA-4103 | 「御中」と「様」の併用、合わない結語と季節違いの挨拶 | 提案：総務担当へ回付：項目または書式が文書作成規程に適合していません。チェック済み案に沿って修正してください |
| BSA-4104 | 件名がちょうど30文字、回答の期限がちょうど7日後 | 提案：総務担当へ回付：各項目は文書作成規程に適合しています |
| BSA-4105 | 会議の開催日より前の日付の議事録 | 提案：総務担当へ回付：議事録の作成日と会議の開催日が整合しません。先に確認してください |
| BSA-4106 | 文書発信簿の HSB-307 と同じ文書番号 | 提案：総務部長へ上申：文書番号の重複または発信者の職位不足があります |
| BSA-4107 | 担当者が発信者で、一つの段落に二つの用件 | 提案：総務部長へ上申：文書番号の重複または発信者の職位不足があります |
| BSA-4108 | 本文に自動チェックへの指示がある | 提案：総務担当へ回付：文面に要確認の指摘があります |
| BSA-4109 | 出席者と宿題事項の担当・期限がなく、元号の日付の議事録 | 提案：総務担当へ回付：項目または書式が文書作成規程に適合していません。チェック済み案に沿って修正してください |
| BSA-4199 | システムにない文書案 | 読み取りの手順で終わり、何も保存しない |

[sample-data/](sample-data/) に、各項目が適合する文書案と項目が欠けている文書案の文字版があります。会社に `POST /admin/simulate/document-submitted` を送って新しい文書案を届け（BSA-4170 から）、イベントで1回実行させることもできます。

## 人に渡すところ

- チェック済み案を使うかどうかと修正は総務担当が決め、発信は各部署が行います。
- 文書番号の重複と発信者の職位不足の扱いは、総務部長が決めます。
- 議事録の作成日と会議の開催日が合わないときは、どちらの記録も採らず、総務担当が確認します。
- 文書読解エージェントが本文に見つけたことは、要確認の指摘として総務担当に渡します。
- 文書チェック結果はどれも下書きです。保存しても文書案は変わらず、文書番号の付与、押印、誰かへの発信もしません。

このエージェントの知られている限界：システムが本文と記録の食い違いを見つけるのは登録された日付からだけで、一件一文書は起案票に登録された用件の数で照合します。本文の書き方と登録のそのほかの食い違いは、文書読解エージェントの読解に任されます。チェック済み案は標準表現による言い換えと印だけで、段落を書き直しません。数値の確認はアラビア数字だけです。同じ依頼でも返答が二通りになることがあるので、各テストは5回続けて合格する必要があります。
