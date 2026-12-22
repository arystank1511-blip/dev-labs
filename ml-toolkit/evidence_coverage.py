"""Measure coverage of annotated evidence IDs for multi-part questions.

JSONL rows: id, facts (mapping fact ID -> list of acceptable evidence IDs),
retrieved (list of evidence IDs). A fact is covered if at least one listed
ID is retrieved. Reports any-fact vs all-facts and unsupported fact IDs.
This checks annotated evidence availability, not answer truth or entailment.
"""
import argparse
import json


def evaluate(rows):
    result, seen = [], set()
    def valid_ids(xs):
        return isinstance(xs,list) and bool(xs) and all(isinstance(x,str) and bool(x.strip()) for x in xs)
    for row in rows:
        key, facts, evidence = (row.get(k) for k in ("id","facts","retrieved"))
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("unique question ID required")
        if (not isinstance(facts,dict) or not facts or any(
                not k.strip() or not valid_ids(v) for k,v in facts.items())):
            raise ValueError(f"{key}: annotated facts need nonempty evidence alternatives")
        if evidence != [] and not valid_ids(evidence):
            raise ValueError(f"{key}: retrieved must be a list of evidence IDs")
        seen.add(key)
        evidence = set(evidence)
        missing = sorted(k for k,v in facts.items() if evidence.isdisjoint(v))
        covered = len(facts)-len(missing)
        result.append(dict(id=key, covered=covered,total_facts=len(facts),missing_facts=missing,
                           any_fact=bool(covered),all_facts=not missing))
    if not result:
        raise ValueError("empty queries")
    n = len(result)
    return dict(queries=n,any_fact_rate=sum(x["any_fact"] for x in result)/n,
                all_facts_rate=sum(x["all_facts"] for x in result)/n,
                macro_fact_coverage=sum(x["covered"]/x["total_facts"] for x in result)/n,
                details=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl")
    args=p.parse_args()
    try:
        with open(args.jsonl,encoding="utf-8") as f:
            report=evaluate(json.loads(line) for line in f if line.strip())
    except (OSError,ValueError,AttributeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
