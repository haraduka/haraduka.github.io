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
