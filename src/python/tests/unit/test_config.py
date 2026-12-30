"""common/config.pyのカナリアテスト。

`src/python/common/config.py`から計算される`REPO_ROOT`が実際のリポジトリルートと
一致することを確認する。パッケージ構成を変更した際に`.parent`の数を
間違えるとサイレントに壊れるため、最も基本的な前提として常に検証する。
"""
from pathlib import Path

from common import config


def test_repo_root_points_to_actual_repo_root() -> None:
    # このテストファイル(src/python/tests/unit/test_config.py)から5階層上がリポジトリルート。
    expected = Path(__file__).resolve().parent.parent.parent.parent.parent
    assert config.REPO_ROOT == expected


def test_repo_root_contains_makefile() -> None:
    assert (config.REPO_ROOT / "Makefile").is_file()


def test_src_root_and_data_root() -> None:
    assert config.SRC_ROOT == config.REPO_ROOT / "src"
    assert config.PYTHON_ROOT == config.SRC_ROOT / "python"
    assert config.DATA_ROOT == config.PYTHON_ROOT / "data"


def test_dotenv_parser_ignores_comments_and_blank_lines(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# comment\n\nFOO=bar\nBAZ=qux\n# another comment\n",
        encoding="utf-8",
    )
    values = config._parse_dotenv(env_file)
    assert values == {"FOO": "bar", "BAZ": "qux"}


def test_dotenv_parser_missing_file_returns_empty() -> None:
    assert config._parse_dotenv(Path("/nonexistent/.env")) == {}
