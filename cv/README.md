# CVのPDF生成

このディレクトリで `make` を実行すると、次の3ファイルを生成します。

- `main.pdf`: CV全体。`../static/kawaharazuka-cv.pdf` にもコピーします。
- `publication.pdf`: `Publications` 見出し以降の業績一覧。
- `simple_cv.pdf`: `Publications` 見出しより前の部分。`Selected Publications` は含みます。

`main.tex` はルートの `python scripts/make_html_from_bib.py` で生成します。
`split_cv.py` がそこから分割用のTeXを生成するため、分割版を直接編集する必要はありません。
`make publication.pdf` または `make simple_cv.pdf` で個別にも生成できます。
必要なコマンドは `python3`、`platex`、`dvipdfmx` です。
