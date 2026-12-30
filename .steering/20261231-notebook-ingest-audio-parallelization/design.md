# 設計: 要約生成とAudio Overview生成のスレッド分離(Issue #5)

## 背景・課題

`notebook_ingest_service.py`は従来、章ごとに「要約生成(`ask`) → Audio Overview生成(`generate audio --wait`)」を完全に順番に実行していた。Audio生成は1章あたり最大20分程度かかるため、ユーザーからは「オーディオ生成に要約まで引きずられて止まって見える」という指摘があった。

要望: 要約は章ごとに逐次処理のままでよいが、Audio生成だけは他の処理をブロックしないように分離してほしい。ただし「どのチャプターのオーディオか」をダウンロード時に取り違えないこと。

## 実機で確認した制約

実際に2つの`generate audio`を同時実行して検証した結果、**1ノートブックにつき同時に実行できるAudio Overview生成は1件まで**であることを確認した(2件目は`RateLimitError rpc_code=USER_DISPLAYABLE_ERROR`で失敗。`--retry`付きでも解消しない)。

→ 複数章のAudioを**同時に**生成する「真の並列」は不可能。ただし「Audio生成の待機中に他の作業(次の章の要約生成)を進める」ことは可能であり、これが今回採用した設計。

## 採用した設計: メインスレッド(要約・逐次) + Audioワーカースレッド(キュー経由で1件ずつ)

```mermaid
flowchart TD
    subgraph Main["メインスレッド(章ごとに逐次)"]
        A1["ch01: ensure_source"] --> A2["ch01: 要約生成(ask)"]
        A2 --> A3["ch01: 要約をfootprintsへ書き込み"]
        A3 -->|"Audio未生成ならキューへ投入\n(AudioJob: chapter, source_id, prompt_path)"| Q[("Audioキュー\nqueue.Queue")]
        A3 --> B1["ch02: ensure_source"]
        B1 --> B2["ch02: 要約生成(ask)"]
        B2 --> B3["ch02: 要約をfootprintsへ書き込み"]
        B3 -->|"キューへ投入"| Q
        B3 --> C1["ch03: ... (以下同様)"]
    end

    subgraph Worker["Audioワーカースレッド(1件ずつ)"]
        Q --> W1["キューから1件取り出し"]
        W1 --> W2["generate audio --no-wait\n(task_id取得)"]
        W2 --> W3["artifact poll で完了待機"]
        W3 --> W4["download audio --artifact task_id\n→ 正しい章のファイル名で保存"]
        W4 --> W1
    end

    Main -.->|"全章キュー投入後、Noneを投入してワーカーへ終了を伝え、join()で待つ"| Worker
```

### ポイント

- **要約は章ごとに逐次実行**(メインスレッド)。変更なし。
- **Audio生成だけを専用ワーカースレッドに分離**し、`queue.Queue`経由で`AudioJob(chapter, index, total, source_id, prompt_path)`を受け取る。メインスレッドはAudio生成の完了を待たずに次の章の要約へ進む。
- Audioワーカーは1件ずつ順番に処理する(前述の制約により同時実行不可のため)。「ワーカーが1件処理している間、メインスレッドは次の章の要約を進められる」ため、Audio待ち時間が要約処理時間で埋まり、体感的な待ち時間が減る。
- **章とAudioの対応付けはsource_id/task_idで管理**し、ダウンロード時は`notebooklm download audio <path> --artifact <task_id> --force`で明示的に指定する。`generate audio`が返す`task_id`はそのまま`artifact_id`として使える仕様(CLIの`poll`/`wait`ヘルプに明記)。「最新のAudioをダウンロード」(`--latest`、デフォルト)ではなく、確実にそのtask_id=artifact_idのものを取得することで、並行処理下での章の取り違えを防ぐ。
- **キャッシュファイル(`.notebook_id`/`.author`/`.sources/*.id`)への書き込みはメインスレッドのみが行う**(`_ensure_source()`/`_ensure_book_notebook()`はメインスレッドからしか呼ばない)。ワーカーには解決済みのsource_idだけを渡すことで、2スレッドが同じキャッシュファイルへ同時書き込みする競合を回避する。
- **章の最終結果(`results`辞書)の書き込み主体は常に1章につき1スレッド**: Audio生成が不要だった章(スキップ・要約のみ)はメインスレッドが、Audio生成が必要だった章はワーカースレッドが書く。どちらが書くかが曖昧にならないよう、メインスレッドはAudioをキューに渡した章についてはresultsへ一切書き込まない。
- **クォータ超過時**: メインスレッド・ワーカースレッドどちらが検知しても、共有の`threading.Event`(`stop_event`)を立てる。メインスレッドはそれ以降の章の処理を打ち切り、ワーカーはキューに残っている未処理分を生成を試みずに読み捨てて終了する(次回実行時に`has_audio()`がFalseのまま残るため、自動的に再開対象になる)。
- **ワーカースレッド内の例外は`Exception`全体を捕捉する**(QuotaExceeded/CalledProcessErrorに加えて想定外のものも)。実装中に実際に踏んだ不具合として、`mkdir`が失敗するような想定外の例外を捕捉し損ねると、そのスレッドが黙って落ち、該当章の`results`エントリが永久に欠落して`ingest()`の最後で`KeyError`になった。これを防ぐための防御的ハンドリング。
- **進捗表示**: 2スレッドが同じ端末行を`\r`で同時に上書きしようとすると表示が壊れるため、Audio生成の経過時間を逐次上書き表示する`StatusLine`(`common/logging_setup.py`)は廃止した。開始・完了のタイミングでのINFOログのみに簡略化している。より洗練された「要約用1行+Audio用1行」の同時表示は、必要になれば別途対応する。

## 実機検証で確認した挙動

2章分のテストデータ(実データのコピー、本番データには一切触れていない)で`cli.notebook_ingest_cli`をフル実行し、ログのタイムスタンプで以下を確認した:

```
20:05:24  ch01: 要約生成が完了しました
20:05:24  [ワーカー] ch01: generate audio実行 → RateLimitErrorで失敗
20:05:24  [メイン]   ch02: 処理開始(ch01のAudio失敗を待たずに即座に次の章へ)
20:05:29  [メイン]   ch02: ソース登録
20:05:30  [ワーカー] ch01: クォータ/レート制限を検知、stop_eventを立てて打ち切り
20:05:39  [メイン]   ch02: 要約生成中...(ch01のクォータ検知と並行して進行)
20:06:11  [メイン]   ch02: 要約生成が完了しました
          → stop_event検知済みのため、ch02のAudioジョブはワーカーで読み捨てられる
          NOTE: しばらく待ってから再度実行すると、完了済みの分はスキップして再開します。
```

ch01のAudio生成が失敗している間も、ch02の要約生成がブロックされずに独立して完了していることが確認できた(設計通りの挙動)。検証に使ったテストノートブック・本ディレクトリ・ログは検証後に削除済み。

## 影響範囲

- `services/notebook_ingest_service.py`: `ingest()`をメインループ+ワーカースレッドの構成に書き換え。
- `repositories/notebooklm_cli_repository.py`: `download_audio()`に`artifact_id`引数を追加。
- `models/audio_job.py`(新規): `AudioJob` DTO。
- `common/logging_setup.py`: `StatusLine`クラスを削除(用途消滅のため)。
- テスト: `tests/service/test_notebook_ingest_service.py`にスレッド分離・キャッシュ排他・クォータ超過時の打ち切り(メイン側/ワーカー側それぞれ)を検証するテストを追加。
