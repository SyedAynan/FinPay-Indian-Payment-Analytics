"""Pure/offline tests for scripts/init_database.py (batch splitting and dry-run ordering)."""

from __future__ import annotations

from scripts.init_database import DEMO_SCRIPTS, SETUP_SCRIPTS, _ordered_scripts, main, split_batches


def test_split_batches_handles_go_separators_and_comments() -> None:
    sql = "SELECT 1;\nGO\nSELECT 2;\n  go  -- trailing comment\nSELECT 3;"
    batches = split_batches(sql)
    assert batches == ["SELECT 1;", "SELECT 2;", "SELECT 3;"]


def test_split_batches_returns_single_batch_without_go() -> None:
    assert split_batches("SELECT 42;") == ["SELECT 42;"]


def test_ordered_scripts_default_and_all() -> None:
    default_names = [p.name for p in _ordered_scripts(include_demos=False)]
    assert default_names == sorted(SETUP_SCRIPTS)
    assert not set(default_names) & set(DEMO_SCRIPTS)

    all_names = [p.name for p in _ordered_scripts(include_demos=True)]
    assert all_names == sorted(SETUP_SCRIPTS + DEMO_SCRIPTS)
    assert len(all_names) == len(SETUP_SCRIPTS) + len(DEMO_SCRIPTS)


def test_dry_run_exits_zero(capsys) -> None:
    assert main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    for name in SETUP_SCRIPTS:
        assert name in out
    assert "06_crud_and_analytics_demo.sql" not in out

    assert main(["--dry-run", "--all"]) == 0
    out_all = capsys.readouterr().out
    for name in DEMO_SCRIPTS:
        assert name in out_all
