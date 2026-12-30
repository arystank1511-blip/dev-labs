"""Replay a synthetic or user-supplied telemetry window at two knowledge cutoffs."""
import argparse
from datetime import datetime
import json
from pathlib import Path
from record_contract import read,utc
from snapshot import build
from cadence import classify,summarize
from anomaly import score
from incidents import group


def replay(rows,meta):
    if utc(meta["early"])>=utc(meta["late"]):raise ValueError("cutoffs must be ordered")
    phases={}
    for phase in ("early","late"):
        snap=build(rows,meta[phase]);coverage=classify(snap,meta["sensors"],meta["start"],meta["end"],meta["step_minutes"])
        scored=score(coverage["slots"]);episodes=group(scored,meta["step_minutes"])
        phases[phase]=dict(as_of=snap["as_of"],not_yet_received=snap["not_yet_received"],
                           replays=snap["replays"],quarantined=snap["conflicts"],off_grid=coverage["off_grid"],
                           counts=summarize(coverage),slots=scored,episodes=episodes)
    changes=[]
    for a,b in zip(phases["early"]["slots"],phases["late"]["slots"]):
        if (a["sensor"],a["at"])!=(b["sensor"],b["at"]):raise ValueError("unmatched window")
        if (a["state"],a["value"],a["score_state"],a["anomaly"])!=(b["state"],b["value"],b["score_state"],b["anomaly"]):
            changes.append(dict(sensor=a["sensor"],at=a["at"],early_state=a["state"],late_state=b["state"],
                                early_score=a["score_state"],late_score=b["score_state"],
                                early_anomaly=a["anomaly"],late_anomaly=b["anomaly"]))
    return dict(scenario=meta,phases=phases,changed_slots=changes,
                note="Late view is retrospective and cannot change what was known at the early cutoff.")


def encode(value):
    if isinstance(value,datetime):return value.isoformat().replace("+00:00","Z")
    raise TypeError(type(value).__name__)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("events");parser.add_argument("scenario");args=parser.parse_args()
    try:r=replay(read(args.events),json.loads(Path(args.scenario).read_text(encoding="utf8")))
    except (ValueError,KeyError,TypeError,OSError) as exc:parser.exit(2,f"{exc}\n")
    print(json.dumps(r,default=encode,ensure_ascii=False,indent=2))


if __name__=="__main__":main()
