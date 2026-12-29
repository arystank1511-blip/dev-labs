"""Turn predicted slots into an advisory, localized clarification checklist.

Predictions may be incomplete. An unavailable prediction is not permission
to proceed. The user or downstream policy must still validate whether a
question is necessary; this tool does not answer tasks or execute actions.
"""
import argparse
import json
from pathlib import Path

from local_probe import VOCAB
from prompt_check import read_rows

QUESTIONS = {
    "ru": {
        "duration":"Какая длительность обязательна?",
        "budget":"Какой предел бюджета нужно соблюдать?",
        "city":"Какой город нужно использовать?",
        "source":"Можешь приложить требуемый исходный материал?",
        "language":"На каком языке нужен результат?",
        "recipient":"Кому предназначен результат?",
        "format":"Какой формат результата обязателен?",
        "other":"Какое недостающее обязательное условие нужно уточнить?",
    },
    "kk": {
        "duration":"Қандай ұзақтық міндетті?",
        "budget":"Қандай бюджет шегін сақтау керек?",
        "city":"Қай қаланы пайдалану керек?",
        "source":"Қажетті бастапқы материалды жібере аласыз ба?",
        "language":"Нәтиже қай тілде қажет?",
        "recipient":"Нәтиже кімге арналған?",
        "format":"Нәтиженің міндетті форматы қандай?",
        "other":"Қандай жетіспейтін міндетті шартты нақтылау керек?",
    },
}


def build(requests, predictions):
    if not requests or predictions.keys() - requests.keys():
        raise ValueError("nonempty requests required; unknown prediction IDs")
    result=[]
    for key, row in requests.items():
        lang, brief = row.get("language"), row.get("brief")
        if lang not in QUESTIONS or not isinstance(brief,str) or not brief.strip():
            raise ValueError(f"{key}: invalid brief or language")
        if key not in predictions:
            result.append({"id":key,"language":lang,"status":"review_missing_prediction","questions":[]})
            continue
        slots=predictions[key].get("predicted")
        if not isinstance(slots,list) or any(slot not in VOCAB for slot in slots) or len(set(slots)) != len(slots):
            raise ValueError(f"{key}: invalid predicted slots")
        result.append({"id":key,"language":lang,"status":"review_questions" if slots else "review_no_questions",
                       "questions":[{"slot":slot,"text":QUESTIONS[lang][slot]} for slot in VOCAB if slot in slots]})
    return {"advisory_only":True,"rows":result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("requests",help="JSONL: id, brief, language")
    p.add_argument("predictions",type=Path)
    args=p.parse_args()
    try:
        predictions=read_rows(args.predictions) if args.predictions.read_text(encoding="utf-8").strip() else {}
        report=build(read_rows(args.requests),predictions)
    except (OSError, ValueError, TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    return 1 if any(r["status"]=="review_missing_prediction" for r in report["rows"]) else 0


if __name__=="__main__":
    raise SystemExit(main())
