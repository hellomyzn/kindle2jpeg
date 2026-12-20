# 用語集

| 用語 | 定義 |
|---|---|
| NotebookLM(Gemini Notebook) | Googleが提供するAIノート/リサーチアシスタント。ソース(資料)を取り込み、要約・Q&A・Audio Overview生成などができる。2026年に「Gemini Notebook」へ改称。 |
| ノートブック(Notebook) | NotebookLM上でソース・要約・Audio Overviewなどをまとめる単位。本プロジェクトでは章ごと、または本ごとに1ノートブックを作る想定。 |
| ソース(Source) | ノートブックに取り込む資料(PDF、テキスト、URL、YouTube動画など)。本プロジェクトでは章ごとのPDFがソースにあたる。 |
| Audio Overview | NotebookLMが生成する、ソース内容を解説するポッドキャスト風の音声コンテンツ。カスタム指示(instructions)でトーンや focus を調整できる。 |
| notebooklm-py | 本プロジェクトで採用する非公式Pythonライブラリ/CLI(`teng-lin/notebooklm-py`)。Googleの内部APIを利用してNotebookLMをプログラムから操作する。MIT License。 |
| NotebookLM Enterprise API | Google Cloud経由で提供される公式API。Google Workspace Enterprise契約(最低15ライセンス、$9/ライセンス/月)が必要で、要約・Audio Overview生成に対応。 |
| Gemini Notebook API (Public Preview) | 2026年11月に登場した、個人Googleアカウント向けの公式API(プレビュー、無料)。2026年12月時点ではノートブック作成・ソース追加のみ対応し、要約・Audio Overview生成は非対応。 |
| マスタートークン認証 | `notebooklm-py`が提供する認証方式の一つ。ブラウザセッションなしで永続的に認証できる(セッション切れの影響を受けにくい)。 |
| 章ごとPDF | Kindleのスクリーンショット(JPEG)を章単位でまとめて1つのPDFにしたもの。NotebookLMへのソース投入単位。 |
