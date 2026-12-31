"""Offline QA comparison on manually constructed bilingual transcript captures.

No speech or model inference is used. Each variant is a fictional transcript
with explicit reference/critical facts; report error rates and independent
acceptance signals rather than combining them into a single quality score.
"""
import argparse
import json
from asr_error_report import evaluate as error_report
from transcript_phrase_audit import evaluate as phrase_report
from segment_interval_alignment import evaluate as alignment_report
from subtitle_quality_check import evaluate as subtitle_report

FIXTURES = [
    {"id":"ru1","language":"ru","reference":"Сегодня решим три задачи",
     "critical":"три задачи","forbidden":"две задачи",
     "a":"Сегодня решим две задачи","b":"Решим три задачи"},
    {"id":"ru2","language":"ru","reference":"Запиши ошибку в тетрадь",
     "critical":"в тетрадь","forbidden":"в телефон",
     "a":"Запиши ошибку в тетрадь","b":"Ошибку запиши в тетрадь"},
    {"id":"kk1","language":"kk","reference":"Таймерді бес минутқа қой",
     "critical":"бес минутқа","forbidden":"он минутқа",
     "a":"Таймерді он минутқа қой","b":"Бес минутқа қой"},
    {"id":"kk2","language":"kk","reference":"Шешімді қайта тексер",
     "critical":"қайта тексер","forbidden":"тексерме",
     "a":"Шешімді қайта тексер","b":"Жауапты қайта тексер"},
]

def run():
    report={"capture_kind":"handwritten_fictional_transcripts_not_asr",
            "note":"No speech, model inference, human readability or real-world quality claim.",
            "variants":{}}
    for variant in ("a","b"):
        rows=[dict(id=r["id"],language=r["language"],reference=r["reference"],
                   hypothesis=r[variant],targets=[dict(id="critical",accepted=[r["critical"]],
                                                        forbidden=[r["forbidden"]])]) for r in FIXTURES]
        reference=[dict(id=r["id"],start_ms=i*3000,end_ms=i*3000+2500)
                   for i,r in enumerate(rows)]
        predicted=[dict(id=r["id"],start_ms=i*3000,end_ms=i*3000+(2500 if variant=="a" else 2400))
                   for i,r in enumerate(rows)]
        captions=[dict(**p,text=r["hypothesis"]) for p,r in zip(predicted,rows)]
        report["variants"][variant]={
            "errors":error_report(rows),"critical":phrase_report(rows),
            "alignment":alignment_report([dict(id=variant,reference=reference,predicted=predicted)]),
            "captions":subtitle_report([dict(id=variant,duration_ms=12000,cues=captions)],
                                       max_cps=20,max_chars=42,max_lines=2,min_duration_ms=1000)
        }
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.parse_args()
    print(json.dumps(run(),ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":main()
