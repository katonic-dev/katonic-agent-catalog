# 日本企業向けの AI エージェント：5 件のテスト付きサンプル

**In English.** Five AI agent examples for companies in Japan, written natively in Japanese and built on the Katonic platform: contract review against the company's own contract review standard, the check of an expense claim and its qualified invoices (適格請求書) against the company's own expense rules, the check of a draft ringi request (稟議書) against the company's own ringi and approval-authority rules with the approval route those rules give, the check of a draft business document (社外文書, 社内文書 or 議事録) against the company's own document rules and standard keigo wordings, and the handling of a customer enquiry ticket against the company's own after-sales rules with a reply draft in keigo. It is specified against one simulated company, Minatoba Group (湊葉グループ), a manufacturing and trading group in Japan with about 1,500 staff, whose systems run with their tests in [demo-japan-company](../demo-japan-company/README.md). Everything a user or the model reads is in Japanese: the records, the rules, the instructions, the tests and the replies. Code, operation names and record ids stay in ASCII. Each agent prepares the work and a named person decides; no agent accepts, signs, seals, approves, numbers or issues a document, sends a reply or pays.

5 件の AI エージェントのサンプルです。日本企業向けに日本語で書き、Katonic プラットフォーム上に構築しています。いずれも一つの架空の会社に基づいて書いています。湊葉（みなとば）グループは、国内の製造・商社グループで、従業員約1,500名、持株会社と製造会社、商社の3社からなり、円で記帳しています。その業務システムはテストとともに [demo-japan-company](../demo-japan-company/README.md) で動きます。契約審査基準は [library/playbook](library/playbook/README.md)、経費精算規程は [library/expense-rules](library/expense-rules/README.md)、稟議規程と稟議書の定型文は [library/ringi-rules](library/ringi-rules/README.md)、文書作成規程と標準表現は [library/document-rules](library/document-rules/README.md)、アフターサービス規程は [library/service-rules](library/service-rules/README.md) にあり、どれもナレッジソースとして使えます。

どの AI エージェントも一つの決まりに従います。エージェントは作業を準備し、決めるのは名前のある担当者です。条項の受入れ、署名、押印、経費精算の承認や支払、稟議の承認や決裁、文書番号の付与や文書の発信、お客様への返信の送信、修理・返品・返金・補償の承諾は、どのエージェントも行いません。返答の最後の行は、決定を名前のある役割に渡します。

## 表を読む前に知っておく四つのこと

- **モデル主導のワークフロー。** システムが数字を照合し、モデルが文章を読み、コードがモデルの回答を確かめます。引用、数字、番号はすべて読み取った記録と一致しなければならず、人が書いた文章はすべて引用され、システムが挙げた不一致の可能性がある箇所はすべて要確認とされます。基準に合わない回答は一度だけ差し戻し、二度目も合わなければ実行を止め、何も保存しません。
- **計算はシステムが行います。** 金額、合計、日数、決裁区分と判定は会社のシステムが示し、それぞれに一文の説明が付きます。エージェントの仕事は読むことです。数字がちょうど限度に当たるときは、どちら側に当たるかをシステムの説明が書きます。
- **会社自身の規程。** エージェントが照らし合わせるのは会社の社内規程で、`library/` にあります。ページとデータは法令の条文を引用せず、実在の会社、製品、官庁、裁判所、個人の名前を挙げません。
- **日本語だけで書くこと。** モデルの回答に日本語では使わない文字（簡体字やハングル）があれば、その欄と文字を示して一度だけ差し戻します。引用は原文のとおりでなければならず、原文にない空白を加えた引用も差し戻します。

## AI エージェント

| # | AI エージェント | すること | 種類と形式 | 人が使う場所 |
|---|---|---|---|---|
| | **法務・契約** | | | |
| 1 | [契約書レビュー](agents/contract-review/) | 取引先から届いた購買契約または販売契約を、契約審査基準 KSK-1 から KSK-8 の項目ごとに照合し、標準・許容・基準外の区分、欠けている必須条項、基準にない条項、本文と別紙の金額の不一致、相手方との未解決の係争を並べ、基準の標準文言を添えて、法務担当に渡します | ワークフロー、イベント起動、モデル主導 | Work Room、自動化 |
| | **経理・経費精算** | | | |
| 2 | [経費精算・適格請求書チェック](agents/expense-claim-check/) | 社員が提出した経費精算申請を、経費精算規程 SSK-1 から SSK-8 で明細ごとに照合し、証憑なし、適格請求書の記載事項の不備、金額・税額の不一致、申請期限超過、事前承認なし、上限超過を示し、重複する証憑、仮払金の精算、承認区分と承認者を別の行に示します。読解エージェントが文面の裏付ける費目を選び、経理担当に渡します | ワークフロー、イベント起動、モデル主導 | Work Room、自動化 |
| | **管理部門（稟議）** | | | |
| 3 | [稟議書作成・チェック](agents/ringi-request-check/) | 各部署が起案した稟議書を、稟議規程 RGK-1 から RGK-8 で照合し、記載事項と添付、稟議金額と内訳、決裁区分、相見積、予算、合議先、決裁希望日までの日数を示し、事後稟議と分割起案の疑いを統制上の確認事項として示します。社員台帳から決裁ルートを示し、定型文でチェック済み案を作り、起案者に渡します | ワークフロー、イベント起動、モデル主導 | Work Room、自動化 |
| | **総務・文書** | | | |
| 4 | [ビジネス文書・議事録作成](agents/business-document-check/) | 各部署が提出した文書案（社外文書、社内文書、議事録）を、文書作成規程 BSK-1 から BSK-8 で照合し、構成項目と添付、文書番号、宛名と敬称、頭語・結語と時候の挨拶、件名、発信者の職位、日付を示し、文書発信簿での番号の重複を示します。標準表現でチェック済み案を作り、総務担当に渡します | ワークフロー、イベント起動、モデル主導 | Work Room、自動化 |
| | **カスタマーサポート・アフターサービス** | | | |
| 5 | [問い合わせ対応・チケット](agents/inquiry-ticket-handling/) | お客様からの問い合わせチケットを、アフターサービス規程 ASK-1 から ASK-8 で照合し、保証期間、返品期限、送料の負担、訪問の手配、補償の上限、サポート課長への上申、最初の回答の期限を示します。読解エージェントがお客様の実際の申し出と、記録と合わない言い分を読み、規程と登録された事実だけを書いた敬語の返信案を作り、サポート担当に渡します | ワークフロー、イベント起動、モデル主導 | Work Room、自動化 |

カタログのすべてのパックの AI エージェント：[all agents](../docs/all-agents.md)。

## AI エージェントが会社のシステムにつながる方法

1. **インポートした API。** 会社が既存の API の OpenAPI ドキュメントをプラットフォームに渡し、各操作がツールになります。
2. **MCP サーバー。** 会社自身のクラスターで動きます。
3. **ナレッジソース。** 会社自身の規程文書を、読む人ごとの権限に応じて索引にします。

自社のシステムをつなぐ前に、架空の会社 [`demo-japan-company/`](../demo-japan-company/README.md) が最初の二つの方法を提供します。その[シナリオページ](../demo-japan-company/SCENARIOS.md)に、各ケースの正しい答えがあります。

## 模擬データ

湊葉グループは架空の企業グループです。このパックに登場する社員、取引先、契約書、経費精算、稟議書、文書、問い合わせをはじめ、すべての記録は模擬データであり、登場する箇所ではそのことを示しています。適格請求書の登録番号はすべて実際の検査用数字の規則に合わず、実在の事業者の番号には当たりません。
