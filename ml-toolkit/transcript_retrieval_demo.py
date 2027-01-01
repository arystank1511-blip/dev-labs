"""Replay a fixed handwritten RU/KK transcript corruption comparison.

Runs actual offline BM25 word/trigram rankings across one- and two-segment
windows at k=1. Also computes WER separately; corruptions are human-authored,
not ASR captures. All facts and relevance supplied by fixture designer.
"""
import argparse
import json
from pathlib import Path
from bm25_search import read
from asr_error_report import evaluate as asr
from transcript_retrieval_eval import evaluate

ROOT=Path(__file__).resolve().parent/"fixtures/transcript-retrieval"


def run(root=ROOT):
    segments=read(root/"segments.jsonl");queries=read(root/"queries.jsonl")
    errors=asr([dict(id=s["id"],language=s["media_id"].split("-")[0],
                    reference=s["reference"],hypothesis=s["hypothesis"]) for s in segments])
    captures={}
    for mode in ("word","char3"):
        for size in (1,2):
            key=f"{mode}-{size}"
            captures[key]=evaluate(segments,queries,mode,k=1,size=size,stride=1)
    return dict(capture_kind="handwritten_transcript_perturbations_not_asr",
                notes="Actual lexical ranking on fictional data; no model inference or semantic extraction.",
                transcript_errors=errors,configurations=captures)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--fixtures",type=Path,default=ROOT);a=p.parse_args()
    try:r=run(a.fixtures)
    except (OSError,ValueError,AttributeError,OverflowError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2,ensure_ascii=False))


if __name__=="__main__":main()
