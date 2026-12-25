# 湊葉グループ（架空）：demo-japan-company

**In English.** A simulated company for testing AI agents written in Japanese: Minatoba Group (湊葉グループ), a manufacturing and trading group in Japan with about 1,500 staff and three group companies, keeping its books in yen. It serves the systems the agents of the japan pack read and save drafts to, each with an OpenAPI 3.0.3 document and an MCP address (streamable HTTP and SSE). Thirteen operations are changes made in the name of a member of staff: they decide, record, send, register, book and close, and are refused when a rule of the company forbids them; no agent of the pack holds one. Every record, rule, operation description and reply a model reads is in Japanese; operation names, field names and record ids are ASCII. The same company date gives the same data on every start. Nothing here describes a real company, product, body, court, place or person, and no law is cited: the positions the agents check against are the company's own rules.

湊葉（みなとば）グループは架空の企業グループであり、本サービスに登場する社員、取引先をはじめ、すべての記録は模擬データです。日本の製造・商社グループの業務システムを模しており、社員数は約1,500名、グループ会社は3社、円で記帳しています。japan パックの AI エージェントが読み取り、下書きを保存する先のシステムで、社員の名前で決定や記録を行う変更の操作もあります。

## システム

| システム | パス | 登録している内容 | 操作 |
|---|---|---|---|
| 組織・取引先 | /registry | グループ会社3社（MNG-）、部署10件（MND-）、記録に登場する社員（MNE-）、取引先（MNP-） | 7件、すべて読み取り |
| 法務 | /legal | 契約審査基準（KSK-）、契約回答手続（KST-）、審査待ちの契約書（MNC-）、係争案件（MNK-）、下書きとして保存した契約レビューメモと相手方への回答案（KTH-）、回答の送信の記録 | 12件：読み取り9件、下書き2件、変更1件 |
| 経理 | /finance | 経費精算規程（SSK-）、経費精算手続（SST-）、社員が提出した経費精算申請と証憑（SSN-）、仮払金（KBR-）、下書きとして保存した経費精算チェック結果、承認記録（SNK-）、仕訳（SWK-） | 12件：読み取り8件、下書き1件、変更3件 |
| 稟議 | /approval | 決裁権限表を含む稟議規程（RGK-）、稟議手続（RGT-）、定型文（TKB-）、各部署が起案した稟議書（RGS-）、予算台帳（YSN-）、下書きとして保存した稟議書チェック結果、統制上の確認、回付、予算の引当の記録 | 14件：読み取り10件、下書き1件、変更3件 |
| 総務・文書 | /office | 文書作成規程（BSK-）、標準表現（HYG-）、文書管理手続（BST-）、文書発信簿（HSB-）、チェック待ちの文書案（BSA-）、下書きとして保存した文書チェック結果、文書番号の付し直しの記録（BNH-） | 11件：読み取り8件、下書き1件、変更2件 |
| アフターサービス | /service | アフターサービス規程（ASK-）、アフターサービス手続（AST-）、顧客台帳（KKD-）、製品台帳（SHN-）、受注（JCU-）、問い合わせチケット（TOI-）、下書きとして保存した対応メモ、対応の決定（KTE-）、返信（HNS-）、訪問の手配（HMN-）、完了の記録 | 13件：読み取り8件、下書き1件、変更4件 |

各システムは、`/<システム>/openapi.json` に OpenAPI ドキュメント、`/<システム>/docs` に API ドキュメントのページ（インターネットからは何も読み込みません）、`/<システム>/mcp` と `/<システム>/sse` に MCP アドレスを持ちます。各操作はデータに対して何をするかを明記しており（`x-effect` が `read`、`draft` または `change`）、POST 操作の概要は（読み取り）、（下書き）または（変更）で終わります。

### 社員の名前で行う変更

変更の操作は、社員番号（MNE-）で名前を示した社員が行うものとして記録します。所属、職位区分、上長は組織・取引先システムの登録によります。会社の規程や手続に反するときは断り、理由となる数値と条を示して、何も変更しません。これらの操作は japan パックのどの AI エージェントにも渡していません。

| システム | 変更の操作 |
|---|---|
| 法務 | `send_contract_reply`（相手方への回答の送信） |
| 経理 | `decide_expense_claim`（承認または差戻し）、`settle_expense_claim`（精算の記帳）、`reverse_expense_settlement`（精算の取消） |
| 稟議 | `confirm_ringi_control_point`（所属部長による統制上の確認）、`submit_ringi_request`（申請）、`record_ringi_step`（承認、同意、決裁、差戻し、否決の記録） |
| 総務・文書 | `assign_document_number`（文書番号の付し直し）、`register_issued_document`（文書発信簿への登録） |
| アフターサービス | `decide_ticket_remedy`（対応の決定）、`send_ticket_reply`（返信の送信）、`arrange_ticket_visit`（訪問の手配）、`close_ticket`（問い合わせの完了） |

送信、記帳、手配は模擬の記録です。契約の締結、押印、実際の支払、サービスの外への送信、記録の削除を行う操作はありません。

各システムの記録と各 AI エージェントの正解は [SCENARIOS.md](SCENARIOS.md) にあります。

## 起動

```
pip install -r requirements.txt
JAPAN_TODAY=2026-11-30 JAPAN_API_KEY=任意のキー uvicorn main:app --port 8080
```

http://localhost:8080/ を開くと各システムの一覧が表示されます。キーを付けて取引先を1社読み取るには次のようにします。

```
curl -H "X-API-Key: 任意のキー" http://localhost:8080/registry/counterparties/MNP-201
```

| 設定 | 内容 |
|---|---|
| `JAPAN_TODAY` | 業務日付（YYYY-MM-DD）。データの日付はすべてここから算出し、同じ日付なら起動のたびに同じデータになります。設定しないときは、起動した日の日付になります |
| `JAPAN_API_KEY` | API キー。`X-API-Key` ヘッダーまたは `Authorization: Bearer` で渡します。ノートパソコンで設定しないときは、キーを生成して一度だけ表示します。クラスターでは必須です |
| `JAPAN_AUTH=off` | キーの確認を無効にします。自分のパソコンでのみ使えます。クラスターでは起動を拒否します |
| `JAPAN_WEBHOOKS`、`JAPAN_WEBHOOK_HOSTS` | 到着イベントの購読（JSON の一覧）と、送信を許可するホスト |
| `DATA_DIR` | 状態をこのディレクトリの JSON ファイルに書き込みます。設定しないときはメモリにのみ保持します |

## AI エージェントの接続

稼働中のサービスで `/connect` を開きます（トップページにリンクがあります）。システムと、AI エージェントに許可する操作を選ぶと、このサービスのアドレスを記入済みの内容がページに表示されます。アドレスとキーを確認する1行のコマンド、MCP クライアント用のプロジェクトファイル `.mcp.json`、そのほかのクライアント用の接続情報、そして1回の実行に印を付けて AI エージェントが何をしたかを確認する3つのリクエストです。ページにキーは表示せず、ファイルとコマンドでは `YOUR_KEY` と書きます。初期設定では読み取りと下書きの保存だけができるアドレスを表示するため、すべての操作ができるアドレスを選ばない限り、ここから接続した AI エージェントはデータを変更できません。

ツールの定義はすべて標準の JSON Schema です。OpenAPI ドキュメントは 3.0 版で、「より大きい」を独自の書き方（`"exclusiveMinimum": true`）で表し、モデルの提供元はそのように書かれたツール一覧を拒否します。そのため MCP のツール一覧では同じ制約を標準の書き方で表し、`tests/test_tool_definitions_are_standard.py` がすべてのツールを検査します。

## テスト担当者の操作

| 操作 | 内容 |
|---|---|
| `POST /admin/reset` | すべてのデータを初期状態に戻します |
| `POST /admin/reset/<システム>` | そのシステムで変更されたデータだけを初期状態に戻します |
| `POST /admin/simulate/<到着イベント>` | 記録が1件届いたことを模擬します。到着イベントの名前と届く記録は [SCENARIOS.md](SCENARIOS.md) のシステムごとの節にあります |
| `GET /admin/changes`、`GET /admin/calls` | 初期データと比べて何が変わったか、どの操作が呼ばれたか。`POST /admin/mark` のあとは `?since=mark` を付けられます |

## データのルール

- 模擬データです。実在の企業、製品、団体、裁判所、地名、人物は登場せず、法令の条文も引用しません。`tests/test_api.py` の `REAL_NAMES` が、テストが照合する一覧です。
- 日付はすべて業務日付から算出します。記録には「昨日」「先週」「3日前」「月曜日」のように、読む日によって意味が変わる表現はありません。
- 記録番号は、大文字2〜4文字、ハイフン、残りの部分からなります。各接頭辞は1つの記録集合だけに属します：MNG、MND、MNE、MNP（組織・取引先）、KSK、KST、MNC、MNK（法務）、SSK、SST、SSN、KBR（経理）、RGK、RGT、TKB、RGS、YSN（稟議）、BSK、HYG、BST、HSB、BSA（総務・文書）、ASK、AST、KKD、SHN、JCU、TOI（アフターサービス）。変更の操作と回答案の保存が書き込む記録の接頭辞は、上の表の各システムの行にあります。
- 金額は 1,280,000円 のように円で、日付は 2026年11月30日 のように西暦で書きます。年度は4月1日に始まり、2026年度のように書きます。
- 社員の氏名は姓と名の間を空けずに書き、よみは姓と名の間を半角スペースで区切ります。

## テスト

```
pip install -r requirements-dev.txt
pytest -q
```

テストでは、このサービスを使って japan パックの AI エージェントのフォルダーも検査し、各ワークフローのコードステップをローカルで実行します。`tools/` のスクリプトは、データとコードから生成するページを書き出します。`join_scenarios.py` は SCENARIOS.md を、`make_workflow_files.py` は各ワークフローのコードステップのファイルを書き出します。`step_shared.py` は、japan パックのすべての `step.py` の先頭に置く共通の部分です。
