"""Classify expected cadence slots, keeping missing, fault and conflict distinct."""
from datetime import timedelta
from record_contract import utc


def classify(snapshot,sensors,start,end,step_minutes):
    start,end=utc(start),utc(end)
    if not isinstance(sensors,list) or not sensors or not all(isinstance(s,str) and s.strip() for s in sensors) or len(set(sensors))!=len(sensors):
        raise ValueError("nonempty distinct sensor IDs required")
    if type(step_minutes) is not int or step_minutes<1 or end<=start:
        raise ValueError("positive cadence and nonempty interval required")
    step=timedelta(minutes=step_minutes)
    if (end-start)%step or (end-start)//step*len(sensors)>100000:
        raise ValueError("whole cadence intervals required (at most 100000 slots)")
    slots={(s,start+i*step):dict(sensor=s,at=start+i*step,state="missing",value=None)
           for s in sensors for i in range((end-start)//step)}
    off_grid=[]
    for row in snapshot["events"]+snapshot["conflicts"]:
        key=row["sensor"],row["event"]
        if key not in slots:
            if row["sensor"] in sensors and start<=row["event"]<end:
                off_grid.append(dict(sensor=row["sensor"],at=row["event"]))
            continue
        state="conflict" if "status" not in row else row["status"]
        slots[key].update(state=state,value=row.get("value") if state=="ok" else None)
    # Future slots are not "missing" until at least one cadence interval elapsed.
    for slot in slots.values():
        if slot["state"]=="missing" and slot["at"]+step>snapshot["as_of"]:
            slot["state"]="pending"
    return dict(slots=list(slots.values()),off_grid=off_grid,step_minutes=step_minutes)


def summarize(report):
    result={}
    for row in report["slots"]:
        counts=result.setdefault(row["sensor"],{s:0 for s in ("ok","fault","conflict","missing","pending")})
        counts[row["state"]]+=1
    return {s:dict(v,expected_due=sum(v[k] for k in ("ok","fault","conflict","missing")),
                   measured=v["ok"]) for s,v in result.items()}
