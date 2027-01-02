"""Separate recorded effect receipts from successful job executions."""
from collections import defaultdict
from attempts import ID,validate
from calendar_slots import utc

def audit_effects(slots,attempts,due,receipts,as_of):
    cutoff=utc(as_of);records=validate(attempts)
    visible={r["attempt_id"]:r for r in records if utc(r["observed_at"])<=cutoff}
    expected=set(slots)
    declared={}
    for row in due:
        if set(row)!={"slot_id","effect_ids","observed_at"} or row["slot_id"] not in expected:
            raise ValueError("invalid due manifest")
        ids=row["effect_ids"]
        if not isinstance(ids,list) or any(not isinstance(x,str) or not ID.fullmatch(x) for x in ids) or len(ids)!=len(set(ids)):
            raise ValueError("unique effect IDs required")
        if utc(row["observed_at"])<utc(row["slot_id"]):raise ValueError("due observation precedes slot")
        if utc(row["observed_at"])>cutoff:continue
        if row["slot_id"] in declared:raise ValueError("duplicate due manifest")
        declared[row["slot_id"]]=set(ids)
    seen=set();by=defaultdict(list);unlinked=[]
    for r in receipts:
        if set(r)!={"receipt_id","attempt_id","effect_id","status","occurred_at","observed_at"}:
            raise ValueError("invalid receipt fields")
        for k in ("receipt_id","attempt_id","effect_id"):
            if not isinstance(r[k],str) or not ID.fullmatch(r[k]):raise ValueError("invalid receipt ID")
        if r["receipt_id"] in seen or r["status"] not in {"recorded","failed","skipped"}:
            raise ValueError("duplicate receipt or invalid status")
        seen.add(r["receipt_id"])
        occurred,observed=map(utc,(r["occurred_at"],r["observed_at"]))
        if occurred>observed:raise ValueError("receipt time invalid")
        if observed>cutoff:continue
        attempt=visible.get(r["attempt_id"])
        if not attempt or attempt["slot_id"] not in expected:
            unlinked.append(r["receipt_id"]);continue
        if attempt["started_at"] is None or occurred<utc(attempt["started_at"]):
            raise ValueError("effect precedes attempt")
        by[attempt["slot_id"]].append(r)
    result=[]
    for slot in sorted(expected):
        rows=by[slot];target=declared.get(slot)
        counts=defaultdict(int)
        for r in rows:
            if r["status"]=="recorded":counts[r["effect_id"]]+=1
        recorded=set(counts)
        result.append(dict(slot_id=slot,due_count=None if target is None else len(target),
            recorded_count=len(recorded),unrecorded_due=None if target is None else sorted(target-recorded),
            unexpected=None if target is None else sorted(recorded-target),
            duplicate_recorded=sorted(x for x,c in counts.items() if c>1),
            failed_receipts=sum(r["status"]=="failed" for r in rows),
            skipped_receipts=sum(r["status"]=="skipped" for r in rows)))
    return dict(slots=result,unlinked_receipts=sorted(unlinked),
                note="Recorded receipt is evidence in the supplied log, not independent external delivery.")
