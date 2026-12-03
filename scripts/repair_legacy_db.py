"""One-time, idempotent repair script for legacy documents.db data quality issues."""

import argparse
import shutil
import sqlite3
from pathlib import Path


def repair_database(db_path: Path, dry_run: bool = False) -> dict:
    """Repair swapped fields, empty filenames, and float noise in `documents`."""
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}")

    if not dry_run:
        backup_path = db_path.with_suffix(db_path.suffix + ".bak")
        if not backup_path.exists():
            shutil.copy2(db_path, backup_path)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, applicant_name, file_path, total_amount FROM documents"
    ).fetchall()

    stats = {"swapped_fields": 0, "empty_filenames": 0, "rounded_totals": 0}
    for row in rows:
        doc_id = row["id"]
        name = row["applicant_name"]
        path = row["file_path"]
        total = row["total_amount"]
        changed = False

        if name.endswith(".docx") and not path.endswith(".docx"):
            name, path = path, name
            stats["swapped_fields"] += 1
            changed = True

        if path == "output/.docx":
            path = f"output/document_legacy_{doc_id}.docx"
            stats["empty_filenames"] += 1
            changed = True

        rounded = round(total, 2)
        if total != rounded:
            total = rounded
            stats["rounded_totals"] += 1
            changed = True

        if changed and not dry_run:
            conn.execute(
                "UPDATE documents SET applicant_name = ?, file_path = ?, total_amount = ? "
                "WHERE id = ?",
                (name, path, total, doc_id),
            )

    if not dry_run:
        conn.commit()
    conn.close()
    return stats


def main():
    parser = argparse.ArgumentParser(description="Repair legacy documents.db records.")
    parser.add_argument("--db-path", type=Path, default=Path("documents.db"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    stats = repair_database(args.db_path, dry_run=args.dry_run)
    print(stats)


if __name__ == "__main__":
    main()
