"""Prepare frozen synthetic re-triage contrasts in plain and structured formats.

A previously reviewed question subset has been answered. One-stage cases
deliberately leave an originally required slot unreviewed: the model must
detect it on re-triage. These are not real user answers.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from local_probe import VOCAB
from prepare import write_jsonl
from prompt_check import read_rows
from retriage_pack import pack

STAGES=("one-resolved","all-resolved")


def prepare(gold):
    families=defaultdict(dict)
    handoff=[]
    plain=[]
    for key,row in gold.items():
        family,lang,stage=(row.get(k) for k in ("family","language","stage"))
        brief,response,initial,reply,expected=(row.get(k) for k in
            ("original_brief","responses","initial_slots","plain_response","expected"))
        if (not isinstance(family,str) or not family.strip() or lang not in ("ru","kk") or stage not in STAGES
                or not isinstance(brief,str) or not brief.strip() or not isinstance(reply,str) or not reply.strip()
                or not isinstance(initial,list) or len(initial)!=2 or any(s not in VOCAB for s in initial)
                or len(set(initial))!=2 or not isinstance(response,dict)
                or set(response)!=(set(initial[:1]) if stage=="one-resolved" else set(initial))
                or expected!=sorted(set(initial)-set(response))):
            raise ValueError(f"{key}: invalid re-triage contrast")
        cell=(lang,stage)
        if cell in families[family]:
            raise ValueError(f"{family}: duplicate re-triage cell")
        families[family][cell]=row
        handoff.append({"id":key,"language":lang,"original_brief":brief,
                        "user_responses":response,"missing_slots":[],"state":"ready_for_retriage"})
        label="Уточнение пользователя: " if lang=="ru" else "Пайдаланушының нақтылауы: "
        plain.append({"id":key,"brief":brief+"\n"+label+reply})
    if not families or any(len(cells)!=4 for cells in families.values()):
        raise ValueError("each family requires all four stage/language cells")
    for family,cells in families.items():
        initial=cells["ru","one-resolved"]["initial_slots"]
        for lang in ("ru","kk"):
            before,after=(cells[lang,stage] for stage in STAGES)
            if (before["original_brief"]!=after["original_brief"]
                    or before["initial_slots"]!=initial or after["initial_slots"]!=initial
                    or any(after["responses"][k]!=v for k,v in before["responses"].items())):
                raise ValueError(f"{family}: stage or language labels are inconsistent")
    structured,_=pack({"retriage_required":True,"rows":handoff})
    return plain,structured


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gold")
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        plain,structured=prepare(read_rows(args.gold))
        args.output.mkdir()
        write_jsonl(args.output/"plain.jsonl",plain)
        write_jsonl(args.output/"structured.jsonl",structured)
    except (OSError,ValueError,TypeError,AttributeError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps({"cases":len(plain),"matched_formats":2}))


if __name__=="__main__":
    raise SystemExit(main())
