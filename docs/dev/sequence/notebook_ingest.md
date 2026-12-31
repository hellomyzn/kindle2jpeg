# notebook_ingest のシーケンス図

[← CLI一覧](../design/README.md) | [設計書](../design/notebook_ingest.md)

> このファイルの位置づけ: [architecture.md](../architecture.md)のパイプライン全体のステージ構成図、[workflow.md](../../workflow.md)「フェーズ2」の利用者目線の操作フロー(人間/自動の色分けフローチャート)とは別物で、`cli`→`controller`→`service`→`repository`の実装レベルの呼び出し順、特にスレッド構成を示す技術ドキュメント。利用者向けの大まかな流れはworkflow.mdを参照し、ここでは重複して説明しない。

## 1. 単体のCLI呼び出し(1章の要約生成 + Audio生成キュー投入)

要約生成はメインスレッドで章ごとに逐次実行し、Audio Overview生成は専用ワーカースレッドにキュー経由で渡す(1ノートブックにつき同時に1件までしかAudio生成できない制約のため)。以下は1章分の主要な流れ(メインスレッド側)。

```mermaid
sequenceDiagram
    actor Makefile
    participant CLI as cli/notebook_ingest_cli.py
    participant Controller as NotebookIngestController
    participant Service as NotebookIngestService
    participant PdfRepo as PdfRepository
    participant CacheRepo as CacheRepository
    participant FpRepo as FootprintsRepository
    participant NbRepo as NotebooklmCliRepository
    participant Worker as Audioワーカースレッド
    participant Queue as audio_queue

    Makefile->>CLI: notebook_ingest_cli ingest --book <本名> --log-file <パス> (コンテナ内)
    CLI->>Controller: handle(book, log_file)
    Controller->>Service: ingest(book)
    Service->>PdfRepo: target_chapters(book)
    Service->>Service: _ensure_book_notebook(book) ※未完了の章が1つでもあれば
    Service->>CacheRepo: read_notebook_id(book)
    alt キャッシュ済みnotebook_idがある
        Service->>NbRepo: use_notebook(notebook_id)
        opt NotebookLM側に見つからない(外部要因で消失)
            Service->>CacheRepo: clear_notebook_and_sources(book)
            Service->>NbRepo: create_notebook(book)
            Service->>CacheRepo: write_notebook_id(book, notebook_id)
        end
    else キャッシュなし
        Service->>NbRepo: create_notebook(book)
        Service->>CacheRepo: write_notebook_id(book, notebook_id)
    end
    Service->>Worker: threading.Thread起動(_audio_worker)

    loop 章ごとに逐次(メインスレッド)
        Service->>FpRepo: summary_exists(book, chapter) / PdfRepo.has_audio(book, chapter)
        alt 要約・Audioともに既存
            Note over Service: スキップ(SKIPPED_EXISTING)
        else 不足あり
            Service->>CacheRepo: read_source_id(book, chapter)
            opt ソース未登録
                Service->>NbRepo: add_source(pdf_path, timeout) / wait_source(source_id, timeout)
                Service->>CacheRepo: write_source_id(book, chapter, source_id)
            end
            opt 要約が必要
                Service->>CacheRepo: read_author(book)
                opt 著者未検出
                    Service->>NbRepo: ask_text(著者名を尋ねるプロンプト, ch00のsource_id)
                    Service->>CacheRepo: write_author(book, author)
                end
                Service->>NbRepo: ask(要約プロンプト, source_id)
                Service->>FpRepo: write_summary_markdown(book, chapter, author, 要約本文)
            end
            alt Audioも必要
                Service->>Queue: put(AudioJob(chapter, source_id, prompt_path))
            else Audioは既存
                Note over Service: results[chapter] = COMPLETED
            end
        end
    end

    Service->>Queue: put(None) ※終了シグナル
    Service->>Worker: join()
    Worker->>NbRepo: start_generate_audio / poll_artifact(ポーリング) / download_audio
    Note over Worker: 完了/失敗/クォータ超過をresultsに書き込む(1章につき書き込み主体はメインかワーカーのどちらか一方)

    Service-->>Controller: GenerationResult(completed/failed/quota_exceeded)
    Controller-->>Makefile: 終了コード(0=成功, 1=失敗, 2=クォータ超過)
```

- クォータ/レート制限はメインスレッド(要約)・ワーカースレッド(Audio)それぞれ独立に検知し、別々の`threading.Event`で打ち切る(Audio側の制限で要約側の残り章まで無関係に打ち切らないため)。
- `.notebook_id`/`.author`/`.sources/*.id`キャッシュファイルへの書き込みはメインスレッドのみが行う。

## 2. `make notebook`全体の合成フロー(select_book → footprints_organize → notebook_ingest → footprints_organize)

`make notebook`は上記の単体呼び出しだけでなく、`Makefile`の`notebook`ターゲットが複数のCLIを順に呼び出す合成コマンドである。

```mermaid
sequenceDiagram
    actor User
    participant Makefile
    participant SelectBook as select_book_cli(ホスト)
    participant Organize as footprints_organize_cli(ホスト)
    participant Ingest as notebook_ingest_cli(コンテナ)

    User->>Makefile: make notebook [book="<本名>"]
    opt book未指定
        Makefile->>SelectBook: python3 -m cli.select_book_cli
        SelectBook-->>Makefile: 選ばれた本の名前
    end
    Makefile->>Organize: footprints_organize_cli --book <本名> --budget <予算> --ensure-task
    Note over Organize: 「本を読む」タスクを先行作成(既にあれば何もしない)
    Organize-->>Makefile: 終了コード(0以外ならここで打ち切り)
    Makefile->>Ingest: docker compose run --rm app notebook_ingest_cli ingest --book <本名>
    Note over Ingest: 章ごとに要約・Audio Overviewを生成(上記1.参照)
    Ingest-->>Makefile: 終了コード(0=全完了, 2=クォータ超過で中断, その他=エラー)
    alt 終了コードが0または2
        Makefile->>Organize: footprints_organize_cli --book <本名> --budget <予算> (--ensure-task無し)
        Note over Organize: 要約整理・「本を読む」タスク更新・全章完了なら02_done/へ移動
        Organize-->>Makefile: 終了コード
    else それ以外(本当のエラー)
        Note over Makefile: footprints_organize_cliは呼ばずに打ち切る
    end
    Makefile-->>User: 完了、またはクォータ超過時は再実行を促すメッセージ
```

利用者向けの同等のフローは[workflow.md](../../workflow.md)「フェーズ2」のフローチャートも参照(人間の操作と自動処理の色分け)。
