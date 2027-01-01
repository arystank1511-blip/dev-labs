"""Compare fictional physical counts to a ledger snapshot; absence is unknown."""
from contract import IDENT

def reconcile(report,observed):
    ledger={x["sku"]:x["balance"] for x in report["items"]}
    if not isinstance(observed,list):raise ValueError("observations must be a list")
    physical={}
    for row in observed:
        if not isinstance(row,dict) or set(row)!={"sku","count"}:
            raise ValueError("invalid count row")
        sku,count=row["sku"],row["count"]
        if not isinstance(sku,str) or not IDENT.fullmatch(sku) or type(count) is not int or count<0 or sku in physical:
            raise ValueError("unique SKU and nonnegative integer count required")
        physical[sku]=count
    details=[]
    for sku in sorted(ledger.keys()|physical.keys()):
        expected=ledger.get(sku);actual=physical.get(sku)
        delta=actual-expected if expected is not None and actual is not None else None
        status=("no_observation" if actual is None else "no_ledger" if expected is None else
                "match" if delta==0 else "mismatch")
        details.append(dict(sku=sku,ledger=expected,observed=actual,variance=delta,status=status))
    return dict(effective_through=report["effective_through"],known_through=report["known_through"],
                checked=sum(r["variance"] is not None for r in details),
                mismatches=sum(r["status"]=="mismatch" for r in details),
                unknown=sum(r["variance"] is None for r in details),items=details)
