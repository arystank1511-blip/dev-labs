"""Profile missingness and distinct values of a local CSV without raw values.

Blank/whitespace counts as missing. Reports counts and cardinality per column;
strictly rejects duplicate headers and ragged rows. No inference of numeric
types, PII detection, or upload.
"""
import argparse
import csv
import json


def profile(reader):
    header=next(reader,None)
    if not header or any(not x.strip() for x in header) or len(set(header))!=len(header):
        raise ValueError("nonempty unique headers required")
    missing=[0]*len(header)
    distinct=[set() for _ in header]
    count=0
    for i,row in enumerate(reader,2):
        if len(row)!=len(header): raise ValueError(f"ragged row {i}")
        count+=1
        for j,v in enumerate(row):
            if v.strip(): distinct[j].add(v)
            else: missing[j]+=1
    return dict(rows=count,columns={name:dict(missing=missing[j],
                                      nonmissing=count-missing[j],distinct_nonmissing=len(distinct[j]),
                                      missing_rate=missing[j]/count if count else None)
                               for j,name in enumerate(header)})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    args=p.parse_args()
    try:
        with open(args.csv,encoding="utf-8",newline="") as f:
            result=profile(csv.reader(f,strict=True))
    except (OSError,ValueError,csv.Error) as e:
        p.exit(2,f"{e}\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
