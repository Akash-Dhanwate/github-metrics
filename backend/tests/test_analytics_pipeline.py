import json
from pathlib import Path

import pytest

from analytics.pipeline import connect, ingest, report

ROOT = Path(__file__).resolve().parents[2]


def test_reproducible_sql_growth_and_idempotence(tmp_path):
    db = connect(tmp_path / "test.sqlite")
    rows = json.loads((ROOT / "analytics/data/demo.json").read_text())
    ingest(db, rows)
    ingest(db, rows)
    assert db.execute("SELECT COUNT(*) FROM snapshots").fetchone()[0] == 10
    growth = [dict(r) for r in db.execute((ROOT / "analytics/queries/growth.sql").read_text())]
    assert growth[0]["full_name"] == "sample/alpha"
    assert growth[0]["net_stars_per_day"] == 2
    assert all(r["full_name"] != "sample/fork" for r in growth)
    assert next(r for r in growth if r["full_name"] == "sample/new")["percent_change"] is None
    assert next(r for r in growth if r["full_name"] == "sample/archived")["net_star_change"] == -2
    report(db, tmp_path / "reports")
    assert (tmp_path / "reports/growth.csv").exists()
    db.close()


def test_invalid_batch_does_not_partially_import():
    db = connect(":memory:")
    rows = json.loads((ROOT / "analytics/data/demo.json").read_text())
    rows[-1]["stars"] = -1
    with pytest.raises(ValueError):
        ingest(db, rows)
    assert db.execute("SELECT COUNT(*) FROM repositories").fetchone()[0] == 0
    db.close()


def test_single_observation_appears_in_coverage_not_growth():
    db = connect(":memory:")
    row = json.loads((ROOT / "analytics/data/demo.json").read_text())[0]
    ingest(db, [row])
    assert len(db.execute((ROOT / "analytics/queries/coverage.sql").read_text()).fetchall()) == 1
    assert db.execute((ROOT / "analytics/queries/growth.sql").read_text()).fetchall() == []
    db.close()
