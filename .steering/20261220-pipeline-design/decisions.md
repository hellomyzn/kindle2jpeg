# 重要な決定事項の記録

## 決定1: `make chapters`の安全装置として`--disallowedTools`と`--max-budget-usd`を追加する

- **決定日**: 2026-12-21
- **背景**: [[blockers]]の障害1の通り、「儲かるスモールビジネス」の章解析で想定外に長時間・大量のツール呼び出し(Bash実行・サブエージェント起動含む)が発生し、ユーザーから中断を求められた。原因調査により、`--allowedTools`は許可リストであって禁止リストではなく、使わせたくないツール(Bash, Task/Agent)を確実に止めるには`--disallowedTools`が必要と判明した。
- **検討した選択肢**:
  1. `--allowedTools`はそのままに、`--disallowedTools "Bash,Task,Agent"`を追加してツール面で禁止する
  2. `--permission-mode`を変更して全体の承認方式を変える
  3. プロンプト文面を変更し、目次形式ごとの探索範囲をより厳密に指示する
- **決定内容**: 選択肢1(`--disallowedTools`の追加)に加え、`--max-budget-usd $(budget)`(Makefile変数`budget?=1`、デフォルト$1)も追加する。
- **採用理由**:
  - 選択肢1は検証済みの根本原因に対する直接的な対処であり、副作用が小さい(元々Read/Write/Globしか使わない想定のタスクなので、Bash/Task/Agentを禁止しても機能に影響しない)。
  - `--max-budget-usd`は、仮に①のツール制限をすり抜けるような別の暴走パターンが今後発生しても、金額ベースで必ず自動停止する最後の砦として機能する。$1というデフォルト値は、正常系(他2冊)の実績コストに対して十分な余裕を持たせつつ、暴走時の被害を1冊あたり$1程度に抑えられる水準として設定した。本ごとに目次が複雑で正当にコストがかかりそうな場合は`make pdf book="..." budget=2`のように個別に引き上げ可能。
  - 選択肢3(プロンプト改善)は目次形式ごとの傾向分析が必要で即効性に欠けるため、まずは①②の安全装置を優先し、再発した場合の追加対応として保留する([[blockers]]に記録済み)。
- **フォローアップ**: 次に目次解析が長引く本が出た場合、`--max-budget-usd`で止まった時のエラーメッセージ・挙動を確認し、必要なら`budget`のデフォルト値を調整する。
- **検証結果(2026-12-21、[[blockers]]の障害2に対応)**: 「儲かるスモールビジネス」で実際に`budget=1`→`budget=3`の順で動作確認した。
  - `budget=1`: Bash/Agentは一度も使われず(Read/Globのみ)、予算が尽きる直前にClaudeが調査済みの章境界を丁寧に報告して自己終了。後続の`split_long_chapters.py`は`chapters.json`不在で明確にエラー終了し、無限ハングは発生しなかった。→ **安全装置の設計通りに動作することを確認**。
  - `budget=3`: 完走し`chapters.json`生成・章分割・画像振り分け(163枚、欠落/重複なし)まで成功。ただしch05/ch06/ch99の境界は予算都合で本文サンプリングからの推定(Claudeが自己申告)。デフォルトの`budget=1`はこの本には不足だが`budget=3`で足りることを確認した。
  - **結論**: デフォルト`budget?=1`は変更せず維持する(通常の本には十分なため)。目次が複雑な本では`budget=3`程度まで本ごとに引き上げる運用とする。

## 決定2: 章境界の自動検出(Claude Code)を完全に廃止し、常に人間の手動仕分けにする

- **決定日**: 2026-12-21
- **背景**: [[blockers]]の障害3の通り、決定1の安全装置導入後もトークン消費・暴走は防げたが、ユーザーから「チャプター振り分けの品質が低い」という根本的な指摘があった。予算内で完走していても、Claudeが特定した章境界の精度が実用に耐えるレベルになかった。
- **検討した選択肢**:
  1. プロンプトをさらに改善し、自動検出の精度を上げる努力を続ける
  2. 自動検出(Claude呼び出し)を完全に廃止し、常に人間が目視で手動仕分けする
- **決定内容**: 選択肢2を採用。`make chapters`コマンドを削除し、`make pdf`実行時に`chapters.json`が無ければ`pipeline/chapters_template.py`が`00_pending/ch00,ch01,ch99`のひな形と`01_approved/`を作成するだけに留める。その後の章ごとの仕分けは全て人間が手動で行う。
- **採用理由**:
  - 精度の問題は、目次形式(印刷ページ番号とKindle Location番号の不一致、マインドマップ形式など)ごとのプロンプトチューニングを繰り返しても本質的に解決しない可能性が高く、確実性を最優先した。
  - 人間は原本画像を数十ページ確認するだけで正確に判断できる作業であり、自動化の恩恵(時間短縮)よりも誤判定のリスク・手戻りコストの方が大きいと判断した。
  - 副次的な効果として、Claude Codeをこのフェーズで一切呼び出さなくなるため、決定1で導入した`--disallowedTools`・`--max-budget-usd`などの安全装置が不要になり、`pipeline/distribute_chapters.py`(自動コピー)・`pipeline/split_long_chapters.py`(自動均等分割)も合わせて削除できた。トークン消費・暴走・精度の3つの問題を同時に解消する、最もシンプルな選択肢である。
- **実施内容**:
  - `Makefile`から`chapters`ターゲット、`budget`/`max_pages`変数を削除。`pdf`ターゲットは`chapters.json`が無ければ`chapters_template.py`を呼ぶだけに簡素化。
  - `pipeline/chapters_manual_fallback.py`を`pipeline/chapters_template.py`にリネームし、「予算超過時のみのフォールバック」から「常用の初期化処理」に変更(`chapters.json`のstatusも`out_of_budget`から`manual`に変更)。
  - `pipeline/distribute_chapters.py`・`pipeline/split_long_chapters.py`を削除(完全に不要になったため。git履歴から復元可能)。
  - `docs/architecture.md`・`docs/workflow.md`・`docs/repository-structure.md`・`design.md`のMermaid図・説明文をすべて新しい手動フローに合わせて更新。
- **フォローアップ**: 人間が30枚超の章を`chNN-0`/`chNN-1`に分割する作業も手動になったため、分割を補助する軽量なスクリプト(画像を指定枚数ずつフォルダ分けするだけのもの)があると負担軽減になるかもしれない。必要になったら追加を検討する。

## 決定3: `chapters.json`の廃止と、`make template`/`make pdf`へのコマンド分割

- **決定日**: 2026-12-21
- **背景1(chapters.jsonの廃止)**: 決定2の実施後も`chapters.json`をセンチネルファイルとして残していたが、ユーザーから「手動で振り分けるなら別にchapters.json要らないのでは」と指摘された。中身が常に固定値(`{"status": "manual", "chapters": []}`)で実データを持たず、`00_pending/`の有無だけで同じ判定ができるため、指摘通り完全に廃止した。
- **背景2(コマンド分割)**: `make pdf`が「1回目はテンプレート作成、2回目はPDF化」という2つの異なる役割を1つのコマンド名で兼ねており、ユーザーから「`make pdf`というコマンド名からはPDFを作る処理だけを連想したい」との指摘を受けた。
- **決定内容**:
  - `chapters_template.py`から`chapters.json`書き込みを削除。Makefileの判定も`chapters.json`の有無ではなく`00_pending/`の有無に変更。
  - `make pdf`からテンプレート作成の自動呼び出しを削除し、新設した`make template book="<本名>"`に分離。`make pdf`は`00_pending/`が無ければエラーで`make template`の実行を案内するだけにする。
  - ついでにテンプレートで作成する章フォルダを`ch00`/`ch01`/`ch99`の3つから`ch00`〜`ch10`・`ch99`(計13個)に拡張(ユーザー要望: 「ch10まで連番で出して欲しい」)。
- **採用理由**: どちらもユーザーからの直接指摘であり、実質的な情報を持たないファイルを残す理由がない・コマンド名と実際の動作を一致させた方が直感的に使える、という判断はいずれも妥当なため、そのまま採用した。
- **実施内容**: `pipeline/chapters_template.py`(chapters.json書き込み削除、ch00〜ch10・ch99生成に変更)、`Makefile`(`template`ターゲット新設、`pdf`ターゲット簡素化)、`pipeline/build_chapter_pdfs.py`(chapters.json関連コード削除)、`design.md`/`workflow.md`/`repository-structure.md`の該当箇所を更新。
