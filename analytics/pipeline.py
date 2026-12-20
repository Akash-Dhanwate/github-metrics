"""Collect public repository snapshots and export SQL growth reports.

Run from the repository root: python -m analytics.pipeline --help
"""

import argparse
import csv
import json
import sqlite3
from datetime import date
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS repositories (
    id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    language TEXT,
    is_fork INTEGER NOT NULL CHECK(is_fork IN (0,1)),
    archived INTEGER NOT NULL CHECK(archived IN (0,1))
);
CREATE TABLE IF NOT EXISTS snapshots (
    repository_id INTEGER NOT NULL REFERENCES repositories(id),
    collected_on TEXT NOT NULL,
    stars INTEGER NOT NULL CHECK(stars >= 0),
    forks INTEGER NOT NULL CHECK(forks >= 0),
    open_issues_and_prs INTEGER NOT NULL CHECK(open_issues_and_prs >= 0),
    PRIMARY KEY(repository_id, collected_on)
);
"""


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    return db


def ingest(db, records):
    """Validate the complete batch before an atomic upsert; daily reruns are idempotent."""
    normalized = []
    for record in records:
        day = date.fromisoformat(record["collected_on"]).isoformat()
        for field in ("id", "stars", "forks", "open_issues_and_prs"):
            if type(record[field]) is not int or record[field] < (1 if field == "id" else 0):
                raise ValueError(f"{field} must be a non-negative integer (id must be positive)")
        if (
            not isinstance(record["full_name"], str)
            or len(record["full_name"].split("/")) != 2
            or not all(record["full_name"].split("/"))
        ):
            raise ValueError("full_name must be owner/repository")
        if record.get("language") is not None and not isinstance(record["language"], str):
            raise ValueError("language must be a string or null")
        if any(type(record[k]) is not bool for k in ("is_fork", "archived")):
            raise ValueError("fork/archive flags must be boolean")
        normalized.append((record, day))
    with db:
        for r, day in normalized:
            db.execute(
                """INSERT INTO repositories VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET full_name=excluded.full_name, language=excluded.language,
                is_fork=excluded.is_fork, archived=excluded.archived""",
                (r["id"], r["full_name"], r.get("language"), r["is_fork"], r["archived"]),
            )
            db.execute(
                """INSERT INTO snapshots VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(repository_id, collected_on) DO UPDATE SET stars=excluded.stars,
                forks=excluded.forks, open_issues_and_prs=excluded.open_issues_and_prs""",
                (r["id"], day, r["stars"], r["forks"], r["open_issues_and_prs"]),
            )
    return len(normalized)


def collect(usernames):
    # Keep offline import/report functionality usable with Python's standard library alone.
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    from datetime import datetime, timezone

    from app.services.github_service import get_user_repositories

    day = datetime.now(timezone.utc).date().isoformat()
    rows = []
    for username in usernames:
        for r in get_user_repositories(username):
            rows.append(
                dict(
                    id=r["id"],
                    full_name=r["full_name"],
                    language=r.get("language"),
                    is_fork=r["fork"],
                    archived=r["archived"],
                    collected_on=day,
                    stars=r["stargazers_count"],
                    forks=r["forks_count"],
                    open_issues_and_prs=r["open_issues_count"],
                )
            )
    return rows


def report(db, output):
    output.mkdir(parents=True, exist_ok=True)
    for query in sorted((Path(__file__).parent / "queries").glob("*.sql")):
        cursor = db.execute(query.read_text())
        with (output / f"{query.stem}.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([column[0] for column in cursor.description])
            for row in cursor:
                writer.writerow(
                    [
                        f"'{v}"
                        if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@"))
                        else v
                        for v in row
                    ]
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("metrics.sqlite"))
    sub = parser.add_subparsers(dest="command", required=True)
    load = sub.add_parser("import", help="Import an explicit JSON snapshot dataset")
    load.add_argument("file", type=Path)
    live = sub.add_parser(
        "collect", help="Collect current public repositories for a declared cohort"
    )
    live.add_argument("usernames", nargs="+")
    export = sub.add_parser("report", help="Export SQL reports as CSV")
    export.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args()
    db = connect(args.db)
    try:
        if args.command == "import":
            print(f"Imported {ingest(db, json.loads(args.file.read_text()))} snapshot rows")
        elif args.command == "collect":
            print(f"Collected {ingest(db, collect(args.usernames))} snapshot rows")
        else:
            report(db, args.output)
            print(f"Reports written to {args.output}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
