# Ingest Lab

A local SQLite inventory-event pipeline, using fictional data. It separates
CSV validation, transactional/idempotent ingestion, receipt and effective
times, reconciliation and structural integrity. No real inventory or
production system is connected. It is not an accounting system.

## Run

```sh
python -m unittest discover -s ingest-lab -v
python ingest-lab/demo.py /tmp/ingest-demo-new
```

The demo requires a **new** output directory; creates a fictional database and
JSON report. First batch creates three events; exact replay has no side effect.
A later batch repeats one existing event and adds an effective-time correction.
The initially known ceramic balance is 7, then 9 when the correction arrives.
The earlier point-in-time view stays 7. A conflicting event ID rejects the
entire third batch, including its otherwise valid new row.

Reconciliation reports one verified match and two unknowns (one SKU without
a physical count, another without a ledger entry). Missing is never treated as
zero. Integrity checks are structural/count consistency, not proof of authentic
business records or an audit-grade immutable ledger.

`python ingest-lab/cli.py --help` documents ingestion, snapshots, reconciliation
and read-only audit. Receipt timestamps must be monotonic for new batches;
effective timestamps may be earlier. Batch replay requires the same receipt
time and same canonical event multiset. No external data is fetched.
