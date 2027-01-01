"""Strict contract for fictional inventory adjustments (no real stock)."""
import csv
import datetime as dt
import re
from dataclasses import dataclass, asdict

FIELDS = ("event_id", "sku", "effective_at", "delta", "reason")
REASONS = {"receipt", "sale", "correction"}
IDENT = re.compile(r"[A-Za-z0-9_-]{1,64}")
STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

@dataclass(frozen=True)
class Event:
    event_id: str
    sku: str
    effective_at: str
    delta: int
    reason: str

def parse(row):
    if set(row) != set(FIELDS) or any(not isinstance(v,str) for v in row.values()):
        raise ValueError("invalid row shape")
    if not IDENT.fullmatch(row["event_id"]) or not IDENT.fullmatch(row["sku"]):
        raise ValueError("invalid ID")
    stamp=row["effective_at"]
    if not STAMP.fullmatch(stamp):
        raise ValueError("UTC seconds required")
    dt.datetime.strptime(stamp,"%Y-%m-%dT%H:%M:%SZ")
    if not re.fullmatch(r"-?[1-9]\d{0,5}",row["delta"]):
        raise ValueError("nonzero integer delta required")
    delta=int(row["delta"])
    reason=row["reason"]
    if reason not in REASONS or reason=="receipt" and delta<0 or reason=="sale" and delta>0:
        raise ValueError("reason and sign mismatch")
    return Event(row["event_id"],row["sku"],stamp,delta,reason)

def read_csv(stream):
    reader=csv.DictReader(stream,strict=True)
    if tuple(reader.fieldnames or ())!=FIELDS:
        raise ValueError("unexpected CSV header")
    for line,row in enumerate(reader,2):
        try:
            yield parse(row)
        except ValueError as exc:
            raise ValueError(f"record {line}: {exc}") from None

def payload(event):
    return asdict(event)
