"""Validate recorded scheduled attempts; observation is distinct from start."""
import re
from calendar_slots import utc
ID=re.compile(r"[A-Za-z0-9_-]{1,64}")
FIELDS={"attempt_id","slot_id","queued_at","started_at","finished_at","observed_at","status"}

def validate(rows):
    seen=set();result=[]
    if not isinstance(rows,list):raise ValueError("attempt list required")
    for r in rows:
        if not isinstance(r,dict) or set(r)!=FIELDS:
            raise ValueError("unexpected attempt fields")
        key=r["attempt_id"]
        if not isinstance(key,str) or not ID.fullmatch(key) or key in seen:
            raise ValueError("unique attempt ID required")
        seen.add(key)
        slot,queued,observed=map(utc,(r["slot_id"],r["queued_at"],r["observed_at"]))
        start=None if r["started_at"] is None else utc(r["started_at"])
        end=None if r["finished_at"] is None else utc(r["finished_at"])
        state=r["status"]
        if state not in {"queued","running","success","failure","cancelled"}:
            raise ValueError("unknown attempt status")
        if not slot<=queued<=observed or (start is not None and not queued<=start<=observed):
            raise ValueError("timestamp order invalid")
        if end is not None and not (start or queued)<=end<=observed:
            raise ValueError("finish timestamp invalid")
        if (state=="queued" and (start is not None or end is not None) or
            state=="running" and (start is None or end is not None) or
            state in {"success","failure"} and (start is None or end is None) or
            state=="cancelled" and end is None):
            raise ValueError("state and timestamps disagree")
        result.append(dict(r))
    return result
