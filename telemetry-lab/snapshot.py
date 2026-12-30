"""Build point-in-time telemetry snapshots; contradictory duplicate events are quarantined."""
from collections import defaultdict
from record_contract import utc


def build(rows,as_of):
    cutoff=utc(as_of)
    groups=defaultdict(list);future=0
    for row in rows:
        if row["received"]>cutoff:
            future+=1;continue
        groups[row["sensor"],row["event"]].append(row)
    events=[];conflicts=[];replays=0
    for (sensor,event),items in sorted(groups.items()):
        signatures={(r["status"],r["value"]) for r in items}
        if len(signatures)>1:
            conflicts.append(dict(sensor=sensor,event=event,count=len(items)))
        else:
            replays+=len(items)-1
            events.append(min(items,key=lambda r:r["received"]))
    return dict(events=events,conflicts=conflicts,replays=replays,not_yet_received=future,as_of=cutoff)
