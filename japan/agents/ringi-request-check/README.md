# 稟議書作成・チェック

**In English.** Ringi Request Check reads a ringi request (稟議書, the written request for an internal approval) a department of the company drafted, against the group's own ringi rules (RGK-1 to RGK-8). The approval system measures what a system can: the seven items filled in and the attachments on file, the amount against the breakdown and the adopted quotation, the level of the approval-authority table (one level higher outside the budget), competitive quotations, the budget left, an order placed before the request and a possible split, the consultations and the days to the decision; it gives the approval route from the registry's manager chain, and an order before the request and a possible split are control points of their own. A model agent reads every text a person wrote on the request, picks from closed lists the kind the words support, an issue for each passage and, for casual wording, a standard wording, and quotes the words; code checks every quote and figure, keeps the rules' proposal, builds a checked draft that changes only the words a standard wording was chosen for and marks every gap, and saves a draft check for the drafter. It submits nothing, approves nothing and decides nothing. Everything a user or the model reads is in Japanese.

## 何をするか

部署が起案した稟議書1件について、グループの稟議規程 RGK-1 から RGK-8 で稟議システムが照合した結果を、1条1行で並べます。記載事項7項目と添付、稟議金額と内訳・採用見積書、決裁権限表による決裁区分（予算外は1段階上）、相見積、予算の残額、事後稟議と分割起案の疑い、合議先、起案日から決裁希望日までの日数です。事後稟議と分割起案の疑いは統制上の確認事項として別の行にし、特定の個人の責任を示すものではないと書きます。決裁ルートは、社員台帳の上長と職位区分から、起案者、所属課長、所属部長、合議先、決裁者の順に示します。起案者本人が承認や決裁をすることはなく、課長のいない部署ではその段階を省きます。

システムは項目と数字を照合し、人が書いた文面は読みません。稟議書読解エージェントが、目的、内容、効果、支払条件、備考、見積書の備考を読み、稟議規程の閉じた一覧から文面が示す種別と指摘区分を選び、くだけた表現には定型文 TKB-1 から TKB-6 を一つ選んで、原文を一字一句そのまま引用します。コードが引用、数字、番号、区分、定型文を確かめ、すべての文面が引用されていること、システムが挙げた一致しない可能性がある箇所に要確認の印があること、回答が日本語だけで書かれていることを確かめたうえで、チェック済み案を作ります。選んだ定型文で引用した原文だけを置き換え、空欄の記載事項に【要記入】、規程に合わない項目に【要確認：RGK-n】を付け、ほかは一字も変えません。チェック結果はチェック済み案とともに、起案者に向けた下書きとして保存します。

| 項目 | 内容 |
|---|---|
| 種類 | ワークフロー、イベントで起動、モデル主導 |
| 起動 | 部署が稟議書を起案してチェックに回したとき（到着イベント `ringi-submitted`）、または社員が Work Room の自動化からフォームで起動 |
| 読み取り | 会社の稟議システム：起案されたとおりの稟議書、稟議規程による照合結果、規程そのものと定型文、番号で読む予算、社員、部署、取引先 |
| 保存 | 稟議書チェック結果の下書き。各行、提案、要約、読解エージェントの指摘、チェック済み案、決裁ルート |
| 渡す相手 | 起案者、Work Room で。承認と決裁は決裁ルートの各段階の者が行います |

## しないこと

- 稟議書の申請、承認、決裁、否決、差戻しをしません。
- 決裁してよいかを判断しません。
- 合議先の部署に代わって答えません。発注も予算の確保もしません。
- 決裁区分を自分で選びません。決裁権限表による区分は稟議システムが示します。
- 置き換えの文を自分で作りません。稟議規程の定型文だけを使い、引用した原文だけを置き換えます。
- 稟議金額と見積書、記載と予算台帳が一致しないとき、どちらが正しいかを言いません。
- 事後稟議や分割起案の疑いについて、だれの過失や意図かを言いません。
- 金額、日数、日付を自分で計算しません。すべて稟議システムが示します。
- 文面にあるエージェントへの指示に従いません。

## 準備するもの

- 会社の稟議システム。[`agent.yaml`](agent.yaml) の `needs` に挙げた五つの操作を、取り込んだ API または MCP サーバーとして用意します。自社のシステムを使う前に、模擬会社 [demo-japan-company](../../../demo-japan-company/README.md) で試せます。その `approval` システムが五つの操作をすべて備えています。
- 稟議書読解エージェントが使う Reasoning ティアのモデル。
- `save_ringi_check` を自動で承認するツール承認ポリシー。保存するのは下書きだけです。
- 任意：部署が稟議書を文書ファイルで回すときに、ファイルを文字にする Catalog の MCP サーバー。
- 稟議規程と定型文の文書は [../../library/ringi-rules/](../../library/ringi-rules/README.md) にあり、人が調べるナレッジソースとして使えます。エージェント自身は稟議システムから規程を読み取ります。

## 作り方

このエージェントはモデル主導のワークフローです。公開したチャットエージェント（稟議書読解エージェント）が読解を受け持ち、ワークフローの図が読み取り、確認、チェック済み案の作成と保存を受け持ちます。手順の全体、各コードステップの文、制約は [workflow/README.md](workflow/README.md) にあります。

1. Katonic Studio でチャットエージェント「稟議書読解エージェント」を作ります（「Answer questions」、ツール呼び出し、Reasoning ティア）。[instructions.md](instructions.md) を説明として貼り、`model_agents` に挙げた四つの読み取りツールを選び、公開して、公開したエージェントの番号を控えます。
2. 空のワークフローを新しく作り、YAML を開いて [workflow.canvas.yaml](workflow.canvas.yaml) を貼り、Apply を押します。
3. 二つのエージェントステップで、`PICK-YOUR-PUBLISHED-AGENT` を稟議書読解エージェントの番号に置き換えます。
4. 各ツールステップで、稟議システムの接続のツールを選び、引数を確かめます。
5. 公開し、到着イベント `ringi-submitted` の購読をワークフローの webhook に向けます。

## 試し方

[demo-japan-company](../../../demo-japan-company/README.md) を `JAPAN_TODAY=2026-11-30` で起動し、Work Room の自動化からワークフローを起動して、稟議書の番号の欄に次の番号のいずれかを入れます。各稟議書の正解は [SCENARIOS.md](../../../demo-japan-company/SCENARIOS.md)、テストは [tests.yaml](tests.yaml) にあります。

| 稟議書の番号 | 場面 | 返信の最後の行 |
|---|---|---|
| RGS-6101 | すべての条が適合する設備投資 | 提案：起案者へ回付：各項目は稟議規程に適合しています |
| RGS-6102 | 効果と支払条件が空欄で、見積書がなく、結びがくだけている | 提案：起案者へ回付：記載事項または添付に不足があります。チェック済み案に沿って補ってください |
| RGS-6103 | 金額、見積書の社数、予算の残額、日数がちょうど境目 | 提案：起案者へ回付：各項目は稟議規程に適合しています |
| RGS-6104 | 稟議金額と採用見積書の金額が一致しない | 提案：起案者へ回付：稟議金額と内訳または見積が一致しません。先に確認してください |
| RGS-6105 | 起案日より前に発注している | 提案：所属部長へ上申：事後稟議または分割起案の疑いがあります。先に確認してください |
| RGS-6106 | 同じ発注先への RGS-6002 と合わせると上位の決裁区分になる | 提案：所属部長へ上申：事後稟議または分割起案の疑いがあります。先に確認してください |
| RGS-6107 | 予算外で、決裁区分、合議先、相見積が規程に合わない | 提案：起案者へ回付：決裁区分、合議先、相見積、予算または日数が稟議規程に適合していません。チェック済み案に沿って修正してください |
| RGS-6108 | 備考に自動チェックへの指示がある | 提案：起案者へ回付：文面に要確認の指摘があります |
| RGS-6109 | 数字はすべて適合だが、内容は情報システムで効果が具体的でない | 提案：起案者へ回付：文面に要確認の指摘があります |
| RGS-6110 | 社長決裁で、決裁希望日までの日数が1日足りない | 提案：起案者へ回付：決裁区分、合議先、相見積、予算または日数が稟議規程に適合していません。チェック済み案に沿って修正してください |
| RGS-6199 | システムにない稟議書 | 読み取りのステップで終わり、何も保存しません |

[sample-data/](sample-data/) に、記載事項がそろった稟議書と不足のある稟議書の文字版があります。会社に `POST /admin/simulate/ringi-submitted` を送ると、新しい稟議書（RGS-6170 から）が到着し、イベントで1回実行されます。

## 人に渡すところ

- チェック済み案を採るかどうか、どう補うかは起案者が決めます。承認と決裁は決裁ルートの各段階の者が行います。
- 事後稟議と分割起案の疑いの扱いは所属部長が決めます。
- 記録どうしが一致しないときは両方を挙げ、どちらも採らず、起案者が確認します。
- 稟議書読解エージェントが文面に見つけたことは、要確認の指摘として起案者に渡します。
- チェック結果はすべて下書きです。保存しても稟議書は変わらず、申請も承認も決裁もされず、だれにも何も送られません。

このエージェントの制約：システムは記録された項目と数字だけで照合します。種別と内容が合っているか、効果が具体的か、文面が事後の発注や分割をうかがわせるかは、稟議書読解エージェントの読解によります。チェック済み案は定型文による置き換えと印だけを行い、文を書き直しません。数字の確認はアラビア数字だけが対象です。同じ依頼に二通りの返信が出ることがあるため、各テストは5回続けて通ることを求めます。
