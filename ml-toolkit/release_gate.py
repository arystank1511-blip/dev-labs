"""Evaluate explicit release checks over named JSON reports.

Policy JSON: array of checks {id,report,path,op,value}; path is a list of
object keys or nonnegative array indices. Operations min/max (inclusive
finite number) or eq (scalar with type-sensitive equality). Provide reports
as NAME=PATH CLI arguments; duplicate IDs/names invalid. Missing values and
wrong types fail closed. No expressions, execution, or automatic deployment.
"""
import argparse
import json
import math


def string(v):
    return isinstance(v,str) and bool(v.strip())


def numeric(v):
    if type(v) is int:return True
    return type(v) is float and math.isfinite(v)


def scalar(v):
    return v is None or type(v) in (str,bool) or numeric(v)


def evaluate(policy,reports):
    if not isinstance(policy,list) or not policy:raise ValueError("nonempty check array required")
    seen=set();details=[]
    for check in policy:
        if not isinstance(check,dict) or set(check)!={"id","report","path","op","value"}:
            raise ValueError("invalid check fields")
        key,report,path,op,limit=(check[k] for k in ("id","report","path","op","value"))
        if not string(key) or key in seen or not string(report):
            raise ValueError("unique check IDs and named report required")
        if not isinstance(path,list) or any(not (type(step) is str or type(step) is int and step>=0) for step in path):
            raise ValueError("path must contain keys or nonnegative indices")
        if op not in ("min","max","eq") or not (scalar(limit) if op=="eq" else numeric(limit)):
            raise ValueError("invalid operation or threshold")
        seen.add(key)
        try:
            actual=reports[report]
            for step in path:
                if type(step) is str and isinstance(actual,dict):actual=actual[step]
                elif type(step) is int and isinstance(actual,list):actual=actual[step]
                else:raise KeyError(step)
        except (KeyError,IndexError):
            passed=False;reason="missing";actual=None
        else:
            if op=="eq":
                valid=scalar(actual)
                passed=valid and (numeric(actual) and numeric(limit) or type(actual) is type(limit)) and actual==limit
            else:
                valid=numeric(actual)
                passed=valid and (actual>=limit if op=="min" else actual<=limit)
            reason="passed" if passed else "threshold" if valid else "invalid_type"
            if not scalar(actual):actual=None
        details.append(dict(id=key,report=report,path=path,op=op,expected=limit,actual=actual,
                            passed=bool(passed),reason=reason))
    return dict(approved=all(row["passed"] for row in details),checks=len(details),
                passed=sum(row["passed"] for row in details),details=details)


def load(path):
    with open(path,encoding="utf-8") as f:return json.load(f)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy");p.add_argument("reports",nargs="+",help="NAME=PATH")
    a=p.parse_args()
    try:
        reports={}
        for arg in a.reports:
            name,sep,path=arg.partition("=")
            if not sep or not string(name) or not path or name in reports:
                raise ValueError("unique NAME=PATH required")
            reports[name]=load(path)
        result=evaluate(load(a.policy),reports)
    except (OSError,ValueError,TypeError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(result,indent=2,allow_nan=False))
    return int(not result["approved"])


if __name__=="__main__":raise SystemExit(main())
