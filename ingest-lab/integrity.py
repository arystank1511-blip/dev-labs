"""Check SQLite structure, referential integrity and accepted-event counts."""
from contextlib import closing
import sqlite3
from pathlib import Path

def audit(conn):
    physical=[row[0] for row in conn.execute("PRAGMA integrity_check")]
    foreign=[tuple(row) for row in conn.execute("PRAGMA foreign_key_check")]
    bad=[dict(r) for r in conn.execute("""
        SELECT b.batch_id,b.accepted,COUNT(e.event_id) AS stored
        FROM batches b LEFT JOIN events e ON e.batch_id=b.batch_id
        GROUP BY b.batch_id HAVING b.accepted!=COUNT(e.event_id) OR b.duplicates<0
        ORDER BY b.batch_id
    """)]
    counts=conn.execute("SELECT (SELECT COUNT(*) FROM batches),(SELECT COUNT(*) FROM events)").fetchone()
    return dict(ok=physical==["ok"] and not foreign and not bad,
                sqlite_integrity=physical,foreign_key_violations=len(foreign),
                batch_count_mismatches=bad,batches=counts[0],events=counts[1])

def audit_file(path):
    # Read-only mode: missing path cannot silently create a database or schema.
    uri=Path(path).resolve(strict=True).as_uri()+"?mode=ro"
    with closing(sqlite3.connect(uri,uri=True)) as conn:
        conn.row_factory=sqlite3.Row
        return audit(conn)
