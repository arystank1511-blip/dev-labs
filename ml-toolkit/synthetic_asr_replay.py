"""Review saved local synthetic-English ASR captures without model or audio.

Validate plan/variant coverage, reference and audio metadata alignment,
then report per-variant WER/CER, timestamps beyond source duration, and
actual lexical search on the resulting transcripts with manual phrase
evidence. No model loading, real-speech claim, or inference of entailment.
"""
import argparse
import json
import re
from bm25_search import read
from asr_error_report import evaluate as errors
from synthetic_asr_capture import validate_plan
from transcript_retrieval_eval import evaluate as retrieval


def checked_audio(row):
    if not isinstance(row,dict) or not isinstance(row.get("sha256"),str) or not re.fullmatch(r"[a-f0-9]{64}",row["sha256"]):
        raise ValueError("audio hash required")
    for key,value in (("sample_rate",16000),("channels",1),("sample_width_bytes",2)):
        if type(row.get(key)) is not int or row[key]!=value:raise ValueError("expected 16kHz mono PCM16")
    if type(row.get("frames")) is not int or row["frames"]<1:raise ValueError("positive audio frames required")
    return row["frames"]


def evaluate(plan,queries,report):
    reference=dict(validate_plan(plan))
    if report.get("capture_kind")!="actual_local_asr_on_original_synthetic_tts":
        raise ValueError("expected actual-local synthetic ASR capture kind")
    variants={"clean":{},"noisy":{}};timing=[]
    for row in report.get("captures",[]):
        key,variant=row.get("id"),row.get("variant")
        if (key not in reference or variant not in variants or key in variants[variant] or
                row.get("reference")!=reference[key] or row.get("language")!="en" or
                not isinstance(row.get("hypothesis"),str)):
            raise ValueError("unique matching case, variant, reference and language required")
        frames=checked_audio(row.get("audio"));end=frames*1000/16000
        segments=row.get("segments")
        if not isinstance(segments,list):raise ValueError("segment list required")
        previous=0
        for i,s in enumerate(segments):
            a,b,text=s.get("start_ms"),s.get("end_ms"),s.get("text")
            if (type(a) is not int or type(b) is not int or not 0<=a<=b or
                    not isinstance(text,str)):raise ValueError("invalid decoded segment")
            if a<previous:timing.append(dict(id=key,variant=variant,segment=i,reason="overlap"))
            if b>end:timing.append(dict(id=key,variant=variant,segment=i,reason="beyond_audio"))
            previous=max(previous,b)
        if row["hypothesis"]!=" ".join(s["text"] for s in segments):
            raise ValueError("hypothesis must match decoded segments")
        variants[variant][key]=row
    if any(rows.keys()!=reference.keys() for rows in variants.values()):
        raise ValueError("capture variants must cover exact plan")
    for key in reference:
        a,b=(variants[v][key] for v in variants)
        if a["audio"]["frames"]!=b["audio"]["frames"] or a.get("noise") is not None or not isinstance(b.get("noise"),dict):
            raise ValueError("clean/noisy frame alignment and noise metadata required")
    queries=list(queries);results={}
    for variant,rows in variants.items():
        capture=[rows[k] for k in reference]
        segments=[dict(id=r["id"],media_id=r["id"],start_ms=0,end_ms=r["audio"]["frames"]*1000/16000,
                       reference=r["reference"],hypothesis=r["hypothesis"]) for r in capture]
        results[variant]=dict(errors=errors(capture),
            retrieval={mode:retrieval(segments,queries,mode,k=1,size=1) for mode in ("word","char3")})
    return dict(capture_kind=report["capture_kind"],cases=len(reference),variants=results,timing_flags=timing)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("queries");p.add_argument("capture")
    a=p.parse_args()
    try:
        with open(a.capture,encoding="utf-8") as f:report=json.load(f)
        r=evaluate(read(a.plan),read(a.queries),report)
    except (OSError,ValueError,AttributeError,TypeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2,ensure_ascii=False))


if __name__=="__main__":main()
