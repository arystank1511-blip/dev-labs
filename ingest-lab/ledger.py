"""SQLite append-only fixture ledger with atomic and idempotent batch intake."""
import hashlib
import json
import sqlite3
from contract import Event, parse, payload, IDENT, STAMP
import datetime as dt

SCHEMA = """
CREATE TABLE IF NOT EXISTS batches(
 batch_id TEXT PRIMARY KEY, digest TEXT NOT NULL, received_at TEXT NOT NULL,
 accepted INTEGER NOT NULL, duplicates INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS events(
 event_id TEXT PRIMARY KEY, sku TEXT NOT NULL, effective_at TEXT NOT NULL,
 delta INTEGER NOT NULL CHECK(delta!=0), reason TEXT NOT NULL,
 batch_id TEXT NOT NULL REFERENCES batches(batch_id)
);
CREATE INDEX IF NOT EXISTS event_sku_effective ON events(sku,effective_at,event_id);
"""

def connect(path):
    conn=sqlite3.connect(path,isolation_level=None)
    conn.row_factory=sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    return conn

def record_tuple(event):
    return (event.event_id,event.sku,event.effective_at,event.delta,event.reason)

def validated(events):
    values=[]
    for event in events:
        if not isinstance(event, Event):raise ValueError("Event required")
        row=payload(event);row["delta"]=str(row["delta"])
        if parse(row)!=event:raise ValueError("invalid event")
        values.append(event)
    if not values:raise ValueError("empty batch")
    return values

def ingest(conn,batch_id,received_at,events):
    if not isinstance(batch_id,str) or not IDENT.fullmatch(batch_id):
        raise ValueError("invalid batch ID")
    if not isinstance(received_at,str) or not STAMP.fullmatch(received_at):
        raise ValueError("UTC receipt timestamp required")
    dt.datetime.strptime(received_at,"%Y-%m-%dT%H:%M:%SZ")
    events=validated(events)
    canonical=sorted((payload(e) for e in events),key=lambda r:json.dumps(r,sort_keys=True))
    digest=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    conn.execute("BEGIN IMMEDIATE")
    try:
        prior=conn.execute("SELECT * FROM batches WHERE batch_id=?",(batch_id,)).fetchone()
        if prior:
            if prior["digest"]!=digest or prior["received_at"]!=received_at:
                raise ValueError("batch ID reused with different contents or receipt")
            conn.execute("COMMIT")
            return dict(batch_id=batch_id,replayed=True,accepted=prior["accepted"],duplicates=prior["duplicates"])
        latest=conn.execute("SELECT MAX(received_at) FROM batches").fetchone()[0]
        if latest is not None and received_at<latest:
            raise ValueError("receipt time precedes previous batch")
        conn.execute("INSERT INTO batches VALUES(?,?,?,0,0)",(batch_id,digest,received_at))
        accepted=duplicates=0
        for event in events:
            existing=conn.execute("SELECT event_id,sku,effective_at,delta,reason FROM events WHERE event_id=?",(event.event_id,)).fetchone()
            if existing:
                if tuple(existing)!=record_tuple(event):
                    raise ValueError(f"conflicting event ID: {event.event_id}")
                duplicates+=1
                continue
            conn.execute("INSERT INTO events VALUES(?,?,?,?,?,?)",(*record_tuple(event),batch_id))
            accepted+=1
        conn.execute("UPDATE batches SET accepted=?,duplicates=? WHERE batch_id=?",(accepted,duplicates,batch_id))
        conn.execute("COMMIT")
        return dict(batch_id=batch_id,replayed=False,accepted=accepted,duplicates=duplicates)
    except BaseException:
        if conn.in_transaction:conn.execute("ROLLBACK")
        raise
