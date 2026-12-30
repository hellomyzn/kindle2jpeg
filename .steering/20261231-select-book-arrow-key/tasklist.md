# タスクリスト

- [x] requirements.md / design.mdの作成
- [x] `pipeline/select_book.py`をcursesベースの矢印キー選択に書き換える
- [x] 構文・importの健全性をローカルで確認する(`python3 -m py_compile`・`import curses`成功)
- [ ] ユーザーによる実機確認(`make notebook`でbook=省略して実行)
- [ ] Issue #6をクローズ

## 完了条件

- `make notebook`(book=省略)で矢印キー+Enterによる選択ができることをユーザーが実機で確認できている。
