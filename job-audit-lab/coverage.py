"""Reconcile expected schedule slots against recorded logical attempts."""
from collections import Counter,defaultdict
from calendar_slots import utc
from attempts import validate

def coverage(schedule,attempts,as_of,grace_seconds):
    cutoff=utc(as_of)
    if type(grace_seconds) is not int or grace_seconds<0:
        raise ValueError("nonnegative integer grace required")
    rows=validate(attempts)
    slots={r["slot_id"]:r for r in schedule["slots"]}
    if len(slots)!=len(schedule["slots"]):raise ValueError("duplicate slot")
    by_slot=defaultdict(list);unmatched=[]
    for r in rows:
        if utc(r["observed_at"])>cutoff:continue
        if r["slot_id"] in slots:by_slot[r["slot_id"]].append(r)
        else:unmatched.append(r["attempt_id"])
    details=[]
    for key,slot in sorted(slots.items()):
        expected=utc(slot["scheduled_at"])
        if expected!=utc(key):raise ValueError("slot ID mismatch")
        age=(cutoff-expected).total_seconds()
        known=by_slot[key]
        successes=[r for r in known if r["status"]=="success"]
        starts=[utc(r["started_at"]) for r in known if r["started_at"] is not None]
        delay=(min(starts)-expected).total_seconds() if starts else None
        if age<0:status="future"
        elif not known:status="pending" if age<=grace_seconds else "missing"
        elif successes:status="success"
        elif any(r["status"]=="running" for r in known):status="running"
        elif any(r["status"]=="queued" for r in known):status="queued"
        elif any(r["status"]=="failure" for r in known):status="failed"
        else:status="cancelled"
        details.append(dict(slot_id=key,local=slot["local"],status=status,
            attempts=len(known),failures=sum(r["status"]=="failure" for r in known),
            successful_attempts=len(successes),start_delay_seconds=delay,
            late_start=delay>grace_seconds if delay is not None else None))
    counts=dict(Counter(r["status"] for r in details))
    return dict(as_of=as_of,grace_seconds=grace_seconds,counts=counts,slots=details,
                unplanned_attempts=sorted(unmatched),
                successful_slots=counts.get("success",0),
                eligible_slots=sum(r["status"] not in {"future","pending"} for r in details))
