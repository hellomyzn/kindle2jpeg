# design.md

## 1. (Issue #9) `parse_chapter_name()`のNFC正規化

`src/python/models/chapter.py`:

```python
import unicodedata

def parse_chapter_name(pdf_path: Path, book: str) -> str:
    stem = unicodedata.normalize("NFC", pdf_path.stem)
    prefix = unicodedata.normalize("NFC", f"{book}_")
    return stem[len(prefix):] if stem.startswith(prefix) else stem
```

比較だけでなく、戻り値の章名自体もNFC化した`stem`から切り出す(以後の`is_excluded_chapter`・`EXCLUDED_CHAPTERS`比較・キャッシュファイル名等、章名を使う全箇所でNFC表記に統一するため)。

`is_excluded_chapter()`は`name.split("-")[0]`を使うだけなので変更不要(入力が既にNFC化されていれば動く)。

### テスト

`tests/unit/test_chapter.py`に、NFD形式のbook引数 + NFC形式のファイル名(またはその逆)の組み合わせで`parse_chapter_name`→`is_excluded_chapter`が正しく`ch00`/`True`になるケースを追加する。

## 2. (Issue #10) クォータ検知の分離

`src/python/services/notebook_ingest_service.py`の`ingest()`:

- `stop_event`を`summary_stop_event`・`audio_stop_event`の2つに分ける。
- メインループの`if stop_event.is_set(): break`→`if summary_stop_event.is_set(): break`。
- メインスレッド側`except QuotaExceeded`→`summary_stop_event.set()`。
- `_audio_worker`内の`except QuotaExceeded`→`audio_stop_event.set()`。worker内の既存の「残りジョブを読み捨てる」判定(`if stop_event.is_set(): continue`)→`audio_stop_event.is_set()`。
- `ingest()`末尾の結果集計: `summary_stop_event.is_set() or audio_stop_event.is_set()`のどちらかが立っていれば、既存の寛容な集計(`[results[c.name] for c in chapters if c.name in results]`)を使い、`status="quota_exceeded"`を返す(exit code・Makefile側の分岐は現状維持、変更不要)。
  - `quota_message`は最初に検知された方(`summary_stop_event`优先、無ければaudio側)を使う。
- 両方のワーカー・メインスレッドの終了待ち合わせ(`worker.join()`等)はそのまま維持。

この変更により、Audio側だけがクォータ制限に達した場合、要約生成は全章を回り切るまで継続する。Audio生成が必要な章は従来通りキューに積まれるが、worker側は`audio_stop_event`が立った時点以降のジョブを生成を試みずに読み捨てる(既存挙動を維持)。

### テスト

`tests/service/test_notebook_ingest_service.py`に、Audioワーカー側だけがQuotaExceededを送出するケースで、メインスレッドが残り章の要約生成を最後まで試みることを確認するテストを追加する。

## 3. (Issue #11) footprints organizeの要約/Audio基準の分離

`src/python/services/footprints_organize_service.py`の`organize()`:

```python
chapters = self._target_chapter_names(book)
if not chapters:
    return OrganizeResult(book=book, status="no_target_chapters")

summary_ready = [c for c in chapters if self._footprints_repo.summary_exists(book, c)]
if not summary_ready:
    return OrganizeResult(book=book, status="no_done_chapters")

has_unorganized = any(
    self._footprints_repo.raw_summary_path(book, c).exists() for c in summary_ready
)
... (organize-book実行、既存通りだが対象をsummary_readyに変更)

summary_paths: dict[str, Path] = {}
for c in summary_ready:
    path = self._footprints_repo.find_organized_path(book, c)
    if path is None:
        ... (既存通りエラー)
    summary_paths[c] = path

fully_done = [c for c in summary_ready if self._pdf_repo.has_audio(book, c)]

... タスク更新: document.update_chapters(fully_done, chapters, summary_paths)
    (summary_pathsはsummary_ready全件分 = Audio未完了でもリンク化される。
     「要約する」「Audio化」の一括チェックはfully_done基準のまま = 全章揃うまでチェックされない)

if len(fully_done) < len(chapters):
    remaining = [c for c in chapters if c not in fully_done]
    return OrganizeResult(book=book, status="pending_remaining", remaining_chapters=remaining)

... 02_done/への移動(既存通り、fully_doneが全章を満たした場合のみ)
```

ポイント: `02_done/`への移動ゲートは`fully_done`(要約+Audio両方)のまま変えない。既存テスト`test_summary_only_done_chapter_blocks_move_to_done`・`test_all_chapters_fully_done_moves_to_done`・`test_summary_missing_for_a_chapter_also_blocks_move_to_done`が全てパスすることを確認する(設計時に手計算で確認済み、実装後に`pytest`で再確認)。

`controllers/footprints_organize_controller.py`の`no_done_chapters`向けメッセージを「要約・Audioがそろっている章」→「要約が完了している章」に文言修正する(意味が変わるため)。

### テスト

`tests/service/test_footprints_organize_service.py`に、要約のみ完了(Audio未完了)の章でもorganize-bookが実行され、「要約を読む」チェックリストへのリンク反映(`update_chapters`呼び出しの引数)が行われることを確認するテストを追加する。
