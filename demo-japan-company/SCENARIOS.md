# シナリオ：湊葉グループ（架空）の記録と各 AI エージェントの正解

**In English.** The scenarios of Minatoba Group, a simulated manufacturing and trading group in Japan: what each system
holds, and for each agent of the japan pack the cases it is tried on and the right answer of each, at the company date
`JAPAN_TODAY=2026-11-30`. This page is written by `tools/join_scenarios.py` from the files in `scenarios/`: change those
and run the script.

湊葉（みなとば）グループは架空の企業グループであり、以下に登場する社員、取引先、契約書をはじめ、すべての記録は模擬データです。`JAPAN_TODAY=2026-11-30` で起動すると、以下の日付、金額、日数がシステムの返す値と一致します。このページは `tools/join_scenarios.py` が `scenarios/` のファイルから書き出しています。内容を変えるときは、そのファイルを修正してからスクリプトを実行してください。

## 組織・取引先（システム：registry）

グループ会社、部署、各システムの記録に登場する社員、および当社と仕入・販売の取引がある取引先を登録しています。ほかのシステムはすべてここを読み取り、ここで記録が変わることはありません。

| 内容 | 番号 | 説明 |
|---|---|---|
| グループ会社 | MNG-1 から MNG-3 | MNG-1 湊葉ホールディングス株式会社（持株会社）、MNG-2 湊葉精機株式会社（製造。業務用空調機器「ソヨハ」を含む）、MNG-3 湊葉商事株式会社（商社） |
| 部署 | MND-1 から MND-10 | 役員室、法務部、経理部、総務部、情報システム部、人事部（以上 MNG-1）、購買部、製造部、カスタマーサポート部（以上 MNG-2）、営業部（MNG-3） |
| 社員 | MNE-1000 から MNE-1904 | 記録に登場する31名。職位区分は役員、部長、課長、一般の4つ。例：MNE-1101 三好由紀子（法務部長）、MNE-1102 小野寺拓海（法務部 主任） |
| 取引先 | MNP-201 から MNP-212 | 仕入先7社、得意先5社（MNP-202 株式会社柊浦パッケージ、MNP-205 梶ヶ丘機工株式会社、MNP-210 株式会社茜浦ホテルズ、MNP-211 雫原フーズ株式会社、MNP-212 株式会社楓ヶ谷ランドリー） |

- `get_counterparty` で `MNP-201` を読み取ると、楡坂精工株式会社、区分は仕入先、取引内容は包装機械用の精密加工部品です。
- `get_counterparty` で `MNP-299` を読み取ると、404 が返ります：「MNP-299 という番号の取引先はありません。取引先の番号は MNP- で始まります。何も保存していません。」
- `get_employee` で `MNE-1502` を読み取ると、川端翔太（人事部 担当）、上長は MNE-1501 岩崎智子（人事部長）です。人事部には課長がいないため、課長の承認が必要な場面では部長が代わって承認します。
