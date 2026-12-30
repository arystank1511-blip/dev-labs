"""Group adjacent flagged cadence slots into inspectable episodes.

Missing readings, faults, conflicting duplicates and numeric anomalies are
separate incident types. Episodes are diagnostic clues, never proof of cause.
"""
from datetime import timedelta


def group(scored,step_minutes):
    if type(step_minutes) is not int or step_minutes<1:raise ValueError("positive cadence required")
    step=timedelta(minutes=step_minutes)
    active={};episodes=[];previous={}
    for row in scored:
        s,t=row["sensor"],row["at"]
        if s in previous and t<=previous[s]:raise ValueError("strict time order per sensor required")
        previous[s]=t
        kind=row["state"] if row["state"] in ("missing","fault","conflict") else "deviation" if row["anomaly"] else None
        old=active.get(s)
        if old and (kind!=old["kind"] or t!=old["end_exclusive"]):
            episodes.append(active.pop(s));old=None
        if kind and old:
            old["end_exclusive"]=t+step;old["slots"]+=1
        elif kind:
            active[s]=dict(sensor=s,kind=kind,start=t,end_exclusive=t+step,slots=1)
    episodes+=active.values()
    return sorted(episodes,key=lambda x:(x["sensor"],x["start"],x["kind"]))
