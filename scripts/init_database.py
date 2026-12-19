"""Apply FinPay India SQL setup scripts to FinTechOpsDB in order.

Default run applies the idempotent schema/seed/view/procedure scripts:
    01_create_schema.sql, 02_create_tables.sql, 03_seed_master_and_demo_data.sql,
    04_create_views.sql, 05_create_procedures.sql, 09_add_risk_and_failure_fields.sql

Pass --all to also run the interactive demo/monitor scripts (06, 07, 08).
Pass --dry-run to only list what would run.
"""

from __future__ import annotations

import argparse
import re
import sys
from contextlib import closing
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

DATABASE_DIR = ROOT_DIR / "database"
SETUP_SCRIPTS = (
    "01_create_schema.sql",
    "02_create_tables.sql",
    "03_seed_master_and_demo_data.sql",
    "04_create_views.sql",
    "05_create_procedures.sql",
    "09_add_risk_and_failure_fields.sql",
)
DEMO_SCRIPTS = (
    "06_crud_and_analytics_demo.sql",
    "07_classroom_demo_rahul.sql",
    "08_dbeaver_live_monitor.sql",
)

_GO_SPLIT = re.compile(r"^\s*GO\s*(?:--.*)?$", flags=re.IGNORECASE | re.MULTILINE)


def split_batches(sql_text: str) -> list[str]:
    """Split a T-SQL script on standalone GO batch separators."""
    return [batch.strip() for batch in _GO_SPLIT.split(sql_text) if batch.strip()]


def _ordered_scripts(include_demos: bool) -> list[Path]:
    names = sorted(SETUP_SCRIPTS + (DEMO_SCRIPTS if include_demos else ()))
    missing = [name for name in names if not (DATABASE_DIR / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing SQL script(s) in {DATABASE_DIR}: {', '.join(missing)}")
    return [DATABASE_DIR / name for name in names]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Apply FinPay India SQL scripts to FinTechOpsDB.")
    parser.add_argument("--all", action="store_true", help="Also run demo/monitor scripts 06, 07, 08.")
    parser.add_argument("--dry-run", action="store_true", help="List scripts and batches without connecting.")
    args = parser.parse_args(argv)

    scripts = _ordered_scripts(args.all)

    if args.dry_run:
        for path in scripts:
            batches = split_batches(path.read_text(encoding="utf-8"))
            print(f"[dry-run] {path.name}: {len(batches)} batch(es)")
        return 0

    from backend.database import get_connection  # imported lazily so --dry-run needs no ODBC driver

    with closing(get_connection(timeout=15, autocommit=True)) as conn:
        cur = conn.cursor()
        db_name = cur.execute("SELECT DB_NAME()").fetchone()[0]
        print(f"Connected to {db_name}; applying {len(scripts)} script(s)...")
        for path in scripts:
            batches = split_batches(path.read_text(encoding="utf-8"))
            for idx, batch in enumerate(batches, start=1):
                cur.execute(batch)
                while cur.nextset():
                    pass
            print(f"  OK  {path.name} ({len(batches)} batch(es))")

    print("FinPay India database init complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
