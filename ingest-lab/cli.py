"""Fictional inventory batch CLI. All data stays local; no external API."""
import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
from contract import read_csv
from ledger import connect,ingest
from snapshot import snapshot,negative_intervals
from reconcile import reconcile
from integrity import audit

def readonly(path):
    conn=sqlite3.connect(Path(path).resolve(strict=True).as_uri()+"?mode=ro",uri=True)
    conn.row_factory=sqlite3.Row
    return conn

def strict_object(pairs):
    obj={}
    for key,value in pairs:
        if key in obj:raise ValueError("duplicate JSON key")
        obj[key]=value
    return obj

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("database")
    sub=p.add_subparsers(dest="command",required=True)
    i=sub.add_parser("ingest")
    i.add_argument("csv")
    i.add_argument("--batch",required=True)
    i.add_argument("--received-at",required=True)
    for command in ("snapshot","reconcile"):
        s=sub.add_parser(command)
        s.add_argument("--effective-through",required=True)
        s.add_argument("--known-through",required=True)
        if command=="reconcile":s.add_argument("counts")
    sub.add_parser("audit")
    a=p.parse_args(argv)
    try:
        if a.command=="ingest":
            with Path(a.csv).open(encoding="utf-8",newline="") as stream:
                events=list(read_csv(stream))
            with closing(connect(a.database)) as conn:
                result=ingest(conn,a.batch,a.received_at,events)
        else:
            with closing(readonly(a.database)) as conn:
                conn.execute("BEGIN")
                if a.command=="audit":result=audit(conn)
                else:
                    result=snapshot(conn,a.effective_through,a.known_through)
                    if a.command=="snapshot":
                        result["negative_ticks"]=negative_intervals(conn,a.effective_through,a.known_through)
                    else:
                        counts=json.loads(Path(a.counts).read_text(encoding="utf-8"),object_pairs_hook=strict_object)
                        result=reconcile(result,counts)
                conn.execute("COMMIT")
    except (ValueError,OSError,sqlite3.Error,csv.Error) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
    return int((a.command=="audit" and not result["ok"]) or
               (a.command=="reconcile" and (result["mismatches"]>0 or result["unknown"]>0)))

if __name__=="__main__":raise SystemExit(main())
