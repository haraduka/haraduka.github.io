## My own profile

https://haraduka.github.io/

## How to update
```
$ ./scripts/make_html_from_bib.py -f main.bib -b base.html -o index.html
```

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
- `% books`: 著書専用セクション。プロフィールにも Books として表示。
- `contribution={chapter}`: 分担執筆として「その他の共著」に分類。
  `{supervisor}` は本人が監修のみの場合に除外、`{lead}` は主著者を指定。
  未指定時は筆頭著者（および note に記載された共同筆頭2名）を主著者扱い。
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
