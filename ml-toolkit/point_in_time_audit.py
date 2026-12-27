"""Check a frozen-model temporal evaluation for known availability leakage.

JSONL: id,split (train/test),prediction_at,features_available_at,
label_available_at. All timestamps are timezone-aware ISO 8601; each
features_available_at is the latest availability time of any used feature.
Train prediction and label availability must not exceed --trained-at;
test predictions must be strictly later. Features must be available by
their own prediction time in both splits. This cannot detect false or
omitted timestamps, label proxies, or leakage inside feature construction.
"""
import argparse
from datetime import datetime, timezone
import json

from bm25_search import read


def timestamp(value):
    if not isinstance(value,str) or "T" not in value:
        raise ValueError("timezone-aware ISO timestamp required")
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.utcoffset() is None:
        raise ValueError("timezone-aware ISO timestamp required")
    return t.astimezone(timezone.utc)


def audit(rows, trained_at):
    frozen=timestamp(trained_at)
    count={"train":0,"test":0}
    failures=[]
    seen=set()
    for row in rows:
        key,split=row.get("id"),row.get("split")
        if not isinstance(key,str) or not key.strip() or key in seen or split not in count:
            raise ValueError("unique row IDs and train/test split required")
        seen.add(key)
        count[split]+=1
        prediction,feature,label=(timestamp(row.get(k)) for k in
                                  ("prediction_at","features_available_at","label_available_at"))
        reasons=[]
        if feature>prediction:
            reasons.append("future_feature")
        if split=="train":
            if prediction>frozen:
                reasons.append("train_prediction_after_freeze")
            if label>frozen:
                reasons.append("train_label_after_freeze")
        elif prediction<=frozen:
            reasons.append("test_prediction_not_after_freeze")
        if reasons:
            failures.append(dict(id=key,split=split,reasons=reasons))
    if not all(count.values()):
        raise ValueError("train and test rows required")
    return dict(healthy=not failures,trained_at=frozen.isoformat(),rows=count,
                invalid_rows=len(failures),failures=sorted(failures,key=lambda row:row["id"]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows")
    p.add_argument("--trained-at",required=True)
    a=p.parse_args()
    try:
        result=audit(read(a.rows),a.trained_at)
    except (OSError,ValueError,AttributeError,TypeError) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,indent=2))
    return int(not result["healthy"])


if __name__=="__main__":
    raise SystemExit(main())
