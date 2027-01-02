"""Expected local-wall-clock jobs, converted explicitly to UTC; no scheduler."""
import datetime as dt
import re
from zoneinfo import ZoneInfo
UTC=dt.timezone.utc

def utc(text):
    if not isinstance(text,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",text):
        raise ValueError("UTC ISO timestamp ending Z required")
    d=dt.datetime.fromisoformat(text[:-1]+"+00:00")
    if d.microsecond:raise ValueError("second precision required")
    return d

def stamp(value):
    return value.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00","Z")

def wall(day,time):
    naive=dt.datetime.combine(day,time)
    return naive

def expected_slots(start_date,end_date,zone,at_times,weekdays):
    """Skip nonexistent DST wall times, preserve both ambiguous UTC instants."""
    start=dt.date.fromisoformat(start_date);end=dt.date.fromisoformat(end_date)
    if end<start or (end-start).days>366:raise ValueError("invalid date range")
    z=ZoneInfo(zone)
    times=[dt.time.fromisoformat(t) for t in at_times]
    if not times or any(t.tzinfo is not None or t.second or t.microsecond for t in times) or len(set(times))!=len(times):
        raise ValueError("unique local HH:MM times required")
    if not weekdays or any(type(x) is not int or not 0<=x<=6 for x in weekdays):
        raise ValueError("weekdays must be integers 0-6")
    result=[];skipped=[]
    for n in range((end-start).days+1):
        day=start+dt.timedelta(days=n)
        if day.weekday() not in weekdays:continue
        for time in sorted(times):
            naive=wall(day,time);matches={}
            for fold in (0,1):
                aware=naive.replace(tzinfo=z,fold=fold)
                instant=aware.astimezone(UTC)
                if instant.astimezone(z).replace(tzinfo=None)==naive:
                    matches[stamp(instant)]=instant
            if not matches:skipped.append(naive.isoformat(timespec="minutes"))
            for key,instant in sorted(matches.items()):
                result.append(dict(slot_id=key,scheduled_at=key,local=instant.astimezone(z).isoformat(timespec="minutes")))
    result.sort(key=lambda r:r["scheduled_at"])
    return dict(zone=zone,slots=result,nonexistent_local=skipped)
