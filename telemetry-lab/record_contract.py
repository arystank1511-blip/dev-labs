"""Validate a fictional temperature event contract without inventing measurements."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

FIELDS={"sensor","event_at","received_at","value","unit","status"}


def utc(value):
    if not isinstance(value,str):
        raise ValueError("timestamp must be a string")
    try: result=datetime.fromisoformat(value.replace("Z","+00:00"))
    except ValueError as exc: raise ValueError("invalid timestamp") from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("timezone required")
    return result.astimezone(timezone.utc)


def validate(row):
    if not isinstance(row,dict) or set(row)!=FIELDS:
        raise ValueError("exact event fields required")
    if not isinstance(row["sensor"],str) or not row["sensor"].strip():
        raise ValueError("sensor ID required")
    event,received=utc(row["event_at"]),utc(row["received_at"])
    if received<event:raise ValueError("received before event")
    if row["unit"]!="C":raise ValueError("expected Celsius; no silent conversion")
    if row["status"] not in ("ok","fault"):raise ValueError("unknown status")
    value=row["value"]
    if row["status"]=="ok":
        if type(value) not in (int,float) or not -50<=value<=100 or not math.isfinite(value):
            raise ValueError("invalid temperature")
    elif value is not None:raise ValueError("fault must not claim a measurement")
    return dict(sensor=row["sensor"],event=event,received=received,value=value,status=row["status"])


def read(path):
    rows=[]
    for n,line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(),1):
        if not line.strip():continue
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate JSON key")
                d[k]=v
            return d
        try:rows.append(validate(json.loads(line,object_pairs_hook=unique)))
        except (ValueError,TypeError,OverflowError) as exc:raise ValueError(f"line {n}: {exc}") from exc
    if not rows:raise ValueError("empty event file")
    return rows
