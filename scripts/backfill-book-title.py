"""One-time, backed-up assignment of a textbook name to current card JSON."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path


def backfill(database: Path, book_title: str) -> tuple[int, Path]:
    book_title = book_title.strip()
    if not book_title:
        raise ValueError("book_title cannot be empty")
    if not database.is_file():
        raise FileNotFoundError(database)
    backup = database.with_name(f"{database.stem}.before-book-title-{datetime.now():%Y%m%d-%H%M%S}.sqlite3")
    with sqlite3.connect(database) as connection, sqlite3.connect(backup) as target:
        connection.backup(target)
        if not any(row[1] == "book_title" for row in connection.execute("PRAGMA table_info(processing_jobs)")):
            raise RuntimeError("Run the 0011 database migration first")
        rows = connection.execute("SELECT id, original_payload, draft_payload, published_payload FROM cards").fetchall()
        with connection:
            for card_id, *payloads in rows:
                updated = []
                for raw in payloads:
                    if raw is None:
                        updated.append(None)
                        continue
                    payload = json.loads(raw)
                    payload.setdefault("source", {})["book_title"] = book_title
                    updated.append(json.dumps(payload, ensure_ascii=False))
                connection.execute("UPDATE cards SET original_payload=?, draft_payload=?, published_payload=? WHERE id=?", (*updated, card_id))
            connection.execute("UPDATE processing_jobs SET book_title=?", (book_title,))
    return len(rows), backup


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("database", type=Path)
    parser.add_argument("book_title")
    args = parser.parse_args()
    count, backup_path = backfill(args.database, args.book_title)
    print(f"Updated {count} cards; backup: {backup_path}")
