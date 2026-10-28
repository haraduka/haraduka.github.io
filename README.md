## My own profile

https://haraduka.github.io/

## How to update
```
$ ./scripts/make_html_from_bib.py -f main.bib -b base.html -o index.html
```

`main.bib` の英語著者名は `Kento Kawaharazuka and Kei Okada` のように
フルネームで記載します。HTML（論文・受賞・プロジェクト・ロボット一覧）と
業績グラフ、CVでは、共通処理 `scripts/author_names.py` により
`K. Kawaharazuka, K. Okada` と表示します。日本語名・団体著者名は省略しません。
`main_simple.bib` とCSVにはフルネームを保持します。

生成処理の構成や、セクション・リンク・CSV項目の追加方法は
[生成スクリプトの開発ガイド](scripts/README.md)を参照してください。

## How to Use Streamlit App
```
$ streamlit run ./scripts/app.py
```

## 業績グラフ・概括表

`python scripts/build_static_charts.py` で `bib_charts.html` を更新します。
概括表は河原塚健人の業績を集計し、括弧内に実行年を含む5暦年の件数を表示します
（2026年実行時は2022〜2026年）。将来年の業績は除外します。
グラフは従来どおり英文雑誌・査読付き国際会議全体を対象とします。

`main.bib` の分類フィールド:

- `publication_type={survey}` / `{commentary}` / `{report}`:
  概括表の「解説論文、総合報告等」に分類し、原著論文から除外。
  Review / Survey はどちらも `survey` を指定。
  未指定の雑誌・査読付き国際会議論文は原著扱い。
- `publication_type={editorial}`: 巻頭言・編集記事。`% workshop_abstract`のetc.として表示し、元の掲載誌・巻号頁は保持する。論文グラフ・概括表・論文CSV・CVの雑誌論文一覧には含めない。
- `% books`: 著書専用セクション。プロフィールにも Books として表示。
- `contribution={chapter}`: 分担執筆として「その他の共著」に分類。
  `{supervisor}` は本人が監修のみの場合に除外、`{lead}` は主著者を指定。
  未指定時は筆頭著者（および note に記載された共同筆頭2名）を主著者扱い。
- `contribution={group_member}`: 団体著者として公表された論文で本人の参加を確認済みの場合に指定。
  著者名を改変せず「その他の共著」に集計する。本人名がないだけでは自動集計しない。
- 論文（解説・総説を含む）の言語は所属セクションで判定するため、`language` は不要。
  和文雑誌・国内会議セクションは和文、英文雑誌・国際会議セクションは英文。
- `% books` は言語別に分かれていないため、著書のみ `language={ja}` / `{en}` を指定する。
  BibTeXキー名は言語判定に使用しない。
- `% invited` 内の `lecture_type={keynote}` / `{plenary}` / `{invited}`:
  本人が英語で登壇した国際会議講演にのみ指定。併設ワークショップを含む。
  `lecture_type` だけで集計対象とし、別の国際区分フラグは不要。
  フラグのない講演（種別が未記載のもの、セミナー等）は概括表に含めない。

Review / Survey はこの概括表では総説として扱います。提出先に独自の分類規定が
ある場合は、その規定に合わせて分類フラグを調整してください。

## 独自メタデータを除いた BibTeX

`python scripts/build_simple_bib.py` で `main_simple.bib` を生成します。
プロフィール生成 (`make_html_from_bib.py`) の実行時にも、
入力Bibと同じ場所に `<入力名>_simple.bib` を自動生成します。
元のBibは変更しません。

除去対象は `award`, `award_personal`, `robots`, `arxiv`, `video`, `website`,
`code`, `slide`, `publication_type`, `contribution`, `lecture_type`, `international`。
書誌情報（`doi`, `isbn`, `note`, `date`, `language` など）、`@string`、コメントは保持します。
独自フィールドを追加した場合は `scripts/build_simple_bib.py` の `CUSTOM_FIELDS` に追加してください。
このエクスポートはリポジトリの書式（1フィールドずつ別行）を対象とし、複数行の値にも対応します。

別の入力・出力を指定する場合:

```bash
python scripts/build_simple_bib.py -f main.bib -o /tmp/publications.bib
```

## News・Mediaの更新と研究室サイトへの同期

`base.html` に直接追記せず、`news.json` と `media.json` を編集して、通常の生成コマンドを実行します。
JSONの掲載順をそのまま使います。同日の項目も複数登録できます。

```json
{
  "date": "2026.10.12",
  "content": [
    "Our new ",
    {"text": "project", "url": "https://example.com/"},
    " is out!"
  ]
}
```

Newsは `news.json` の配列に上の形式で追加します。リンクが不要なら `content` は
`["お知らせの本文"]` だけです。文字は通常の文字で記入し、HTMLタグやTeXエスケープは不要です。
Mediaは `media.json` に `date`、`title`、`outlet`（媒体名）、`url` を記入します。
日付は `YYYY.MM.DD` 形式です。

```bash
python scripts/make_html_from_bib.py
cp main.bib news.json media.json ../evarlab.github.io/
cd ../evarlab.github.io
npm test
npm run build
```

同じJSONをevarlab側のトップページのNewsと、`/papers/#media` のMedia欄に使います。
両サイトともNewsの先頭20件を表示し、残りは展開できます。
共有データの正本はこのリポジトリとし、更新時に3ファイルをまとめてコピーしてください。

## 掲載年・情報源の扱い

論文の `year` は、巻号が確定している場合は出版社の最終掲載版の年を使い、
巻号未確定の場合はオンライン公開年を使います。DOIやBibTeXキーに含まれる年は
掲載年とは限らないため、既存のキーは改名しません。会議発表年・受賞日は別情報として保持します。
`main.bib` と `base.html` を正本とし、CVの手書き部分もこれらに合わせて更新します。
