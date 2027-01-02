"""Distinguish scheduling lag, wait, execution, and observation lag."""
from attempts import validate
from calendar_slots import utc

def duration(a,b):
    return (utc(b)-utc(a)).total_seconds() if a is not None and b is not None else None

def analyze(attempts,as_of):
    cutoff=utc(as_of)
    result=[]
    for a in validate(attempts):
        if utc(a["observed_at"])>cutoff:continue
        slot,queued,start,finish,observed=(a[k] for k in ("slot_id","queued_at","started_at","finished_at","observed_at"))
        result.append(dict(attempt_id=a["attempt_id"],slot_id=slot,status=a["status"],
            schedule_to_queue_seconds=duration(slot,queued),
            queue_to_start_seconds=duration(queued,start),
            execution_seconds=duration(start,finish),
            queue_to_finish_seconds=duration(queued,finish),
            finish_to_observation_seconds=duration(finish,observed),
            open_age_seconds=duration(queued,as_of) if finish is None else None))
    return dict(attempts=result,as_of=as_of,
                note="Components require observed boundary timestamps; unfinished and unknown intervals remain null.")
