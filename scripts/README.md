# 文献からのページ生成

リポジトリのルートで実行します。従来のコマンドとオプションをそのまま使えます。

```bash
python scripts/make_html_from_bib.py -f main.bib -b base.html -o index.html
```

処理は次の順番で進みます。

1. `bib_parser.py` の `read_bibliography()` が、セクション別の文献データを読み込みます。
2. `publication_renderer.py` の `render_publications()` が、HTMLとCVの断片を作ります。
3. `publication_exports.py` の `render_csv_exports()` が、JST・JSPS向けCSVを作ります。
4. `make_html_from_bib.py` が、断片をベースファイルのマーカー位置に挿入して保存します。
   `build_simple_bib.py` で独自メタデータを除いたBibTeXも保存します。

描画処理は入力データを書き換えません。著者名の省略は `author_names.py` で表示時に行い、
CSVと簡易BibTeXにはフルネームを保持します。

## 変更する場所

| 変更したい内容 | 編集箇所 |
| --- | --- |
| 論文・講演・著書の追加 | `main.bib` の該当セクション |
| セクションの順序・見出し・追加 | `publication_renderer.py` の `SECTIONS` |
| DOI・動画などのリンク追加／ラベル変更 | 同ファイルの `LINKS` |
| 著者・巻号・ページ・受賞・注記の表示 | 同ファイルの `render_authors()`、`render_details()`、`render_paper()` など |
| BibTeXのアクセント文字・特殊記号のWeb表示 | `tex_text.py` の `ACCENTS`、`SYMBOLS`、`tex_to_html()` |
| プロジェクト・動画カードの見た目 | `templates/project.html`、`templates/video.html` |
| ページ全体のレイアウト | ルートの `base.html`、`projects_base.html` など |
| CSVの列や分類 | `publication_exports.py` の `CSV_COLUMNS`、`EXPORT_RULES`、各 `*_row()` |
| 新しい出力ファイル | `make_html_from_bib.py` の `generate()` と `parse_args()` |

### セクションを追加する

`SECTIONS` に `Section` を追加し、同じキーの `% セクション名` を `main.bib` に記載します。
キーはPythonの識別子と同様に英数字とアンダースコアで付けてください。

```python
Section("new_conferences", " New Conferences ", style="conference")
```

`style` は `journal`、`conference`、`domestic_conference`、`preprint`、`talk`、`book`。
既存の種類なら描画処理の追加は不要です。独自のレイアウトが必要なら `render_paper()` に
分岐を追加します。新しい種類に受賞表示が必要かも `render_award_entries()` で確認してください。

- `japanese=True`: 日本語の本人名も強調表示・個人賞の判定対象にします。
- `featured=True`: プロジェクト・動画・ロボット別ページにも掲載します。
- `cv="マーカー名"`: CVに掲載し、`cv/base.tex` の対応するマーカーへ挿入します。

CSVにも含める場合は `EXPORT_RULES` に同じセクションキーを追加します。
この表の順序がCSVの出力順序になります。

### 入力形式と既存仕様

パーサーはこのリポジトリ用です。`@string`、`% セクション名`、1行1フィールドの
エントリーを扱います。複数行の値やBibTeXの式評価には対応していません。
新しい単一値のフィールドは自動で保持されるため、パーサーの条件分岐を増やす必要はありません。
`award` と `award_personal` は同じエントリー内に複数回記載できます。

TeXの特殊記号は、Web表示時に `tex_text.py` でUnicodeへ変換してからHTMLとして
エスケープします。例えば `\&` は `&`、`Sch{\"u}rmann` は `Schürmann`、
`Fran\c{c}ois` は `François` と表示します。著者名・タイトル・誌名・注記・受賞名・
カード・業績グラフに適用します。`\textit{...}` などの文字装飾命令は中身の文字を表示します。
単独の `~` は空白に変換せず、そのまま表示します（`\~{n}` → `ñ` のアクセント変換は行います）。
URLにはこの変換を適用しません。元のBibTeXとCV向け出力にはTeX表記を保持します。
一般的な文字表記の変換が対象で、任意のTeXマクロや数式の組版は行いません。

文献内の受賞表示には全受賞を載せます。独立した受賞一覧の個人賞は、本人が筆頭著者の
文献のみ対象です。ワークショップの受賞一覧には注記も載せ、日付順に並べます。
日付がなければ発表年で並べます。

CSVは従来の提出用レイアウトを維持しています。特にJSTは雑誌形式が10列、会議形式が7列で、
ワークショップはJSTでは雑誌形式、JSPSでは国際会議形式になります。
提出様式を変更する場合は、この振り分けと列定義を併せて確認してください。

カードテンプレートはPythonの `str.format()` を使います。プレースホルダー以外の
JavaScript/CSSの波括弧は `{{` と `}}` にしてください。

## 検証

```bash
python -m unittest discover -s scripts/tests
```

テストは一時ディレクトリに全ページを生成し、チェックインされたHTML・CV・簡易BibTeXと
比較します。受賞条件、セクションごとの表示差、CSVの列数・引用符・分類も検証します。
文献や表示を意図的に変更した場合は、まず上記の生成コマンドで出力を更新し、差分を確認してから
テストを実行してください。

## 共通のNews・Mediaデータ

`site_updates.py` がルートの `news.json` と `media.json` を読み込み、日付とリンクを検証して
HTMLを作ります。`base.html` の `news_replace_by_python` と `media_replace_by_python` に
挿入します。既存の `main.bib` と同様、データとページのレイアウトを別々に編集できます。
JSONの形式とevarlabへのコピー手順はルートのREADMEを参照してください。

別のデータファイルを使う場合:

```bash
python scripts/make_html_from_bib.py --news /path/to/news.json --media /path/to/media.json
```

### Newsの記載ルール

`news.json` は出来事の日付の新しい順に並べます。日本語の講演・論文・賞は日本語、
英語のものは英語で記載し、日本語は「。」、英語は「.」で終えます。
予定の告知より、実施・採択・受賞など確定した出来事を短く伝えます。

- 招待講演：1講演につき1件。「○○にて『題目』の招待講演を行いました。」／
  `I gave an invited talk at EVENT.`。基調講演は `a keynote talk`、全体講演は `a plenary talk`。
  同じ機会のパネリストは同じ記事に含めます。
- 雑誌論文：1論文につき1件。`Our paper “TITLE” was accepted for publication in JOURNAL.`。
  和文は「論文『題目』が誌名に採択されました。」。実際の出版日が確認できる場合は
  「掲載されました」／`was published in`も使用できます。採択日を出版日として扱いません。
- 受賞：1賞・1対象につき1件。「『研究名』の研究が○○賞を受賞しました。」／
  `Our paper received the AWARD at EVENT.`。個人賞は実際の受賞者を明示し、
  最終候補は `was named an AWARD finalist` として受賞と区別します。
- 国際会議：1会議・1開催年につき1件。
  `N papers were accepted at CONFERENCE (M first-authored).`。
  雑誌論文の会議発表を含む場合は `including K journal presentations` を補います。
  同じ会議の採択・発表の記事を重複して作りません。
- 国内学会：1会議・1開催年につき1件。
  「○○にてN件の発表を行いました（主著M件）。」。採択だけ確認できる時点では
  「N件の発表が採択されました。」とし、開催前に発表済みとは書きません。
- ワークショップ主催：終了後は `We organized the TITLE workshop at CONFERENCE.`。
  開催前の主催予定はActivities欄に記載し、Newsを実施済みに書き換えません。

講演日は `main.bib` の日付と照合します。採択・受賞の発表日は、既存の記録を保持します。
論文の題名は `main.bib` の正式題名を使い、題名または会議名にリンクを付けます。
過去のプレプリント公開・採択・発表の重複記事は、情報とリンクを一つにまとめます。
削除済みのNewsを、一覧の自動生成によって復元しないでください。

新規に補充する採択・掲載Newsでは、`paper_key`（会議集計は`paper_keys`）で
`main.bib` のエントリーを記録できます。`date_basis` は `accepted`（確認済み採択日）、
`published`（確認済み公開日）、`announcement`（News掲載日）のいずれかです。
採択日不明の過去の採択を補う場合は、掲載日を使って `announcement` と記録し、
出版社の公開日やarXiv投稿日を採択日に置き換えないでください。
確認資料は任意の `source` に保存します。これらの補助フィールドは本文には表示しません。

終了済みの会議を後から補う場合は、採択日不明の記事を今日付で掲載せず、
開催日を確認して `We presented N papers at CONFERENCE.` と記載できます。
会期最終日でまとめる場合は `date_basis: conference_end` とし、`source` に開催日確認用URLを残します。

Newsの論文紹介は、KKawaharazukaによる宣伝投稿日（日本時間）を優先します。
`date_basis: social_post` とし、`source` に投稿URL、必要なら `source_mirror` に確認用ページを保存します。
公開記事に埋め込まれた本人の投稿も確認資料にできます。検索の「○週間前」だけで日付を逆算しません。
投稿日が不明な場合は確認済みの採択・公開日を暫定的に使い、今日の日付に置きません。
本人がまだ宣伝していないと指定した論文は、main.bibに載っていてもNewsには追加しません。
2026-11-15時点でCALVADOS（TRO）と岩田氏の大車輪（ADRR）は未宣伝のためNews対象外です。
この方針は、上記の採択日不明時に掲載日を使うルールに優先します。
