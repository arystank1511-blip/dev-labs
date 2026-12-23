"""Render an offline HTML dashboard from named metrics in a JSON object.

Example input {"Retrieval hit@3":0.8,"Recall@3":0.6,"Requests":15}.
Accepts finite nonnegative numbers as before, or rate objects with integer
numerator and denominator (0/0 is not measured, not zero). No external scripts
or network calls; original flat numeric values retain their presentation.
"""
import argparse
import html
import json
import math
from pathlib import Path


def rate_text(obj):
    if set(obj) != {"numerator", "denominator"}:
        raise ValueError("rate needs numerator and denominator")
    n, d = obj["numerator"], obj["denominator"]
    if type(n) is not int or type(d) is not int or not 0 <= n <= d:
        raise ValueError("invalid rate counts")
    if not d:
        return "Not measured", "0 eligible cases"
    return f"{n/d:.1%}", f"{n} / {d} cases"


def render(metrics):
    if not isinstance(metrics,dict) or not metrics:
        raise ValueError("nonempty object of numeric metrics required")
    cards=[]
    for name,value in metrics.items():
        if not isinstance(name,str) or not name.strip():
            raise ValueError("nonempty metric name required")
        if isinstance(value,dict):
            display, support = rate_text(value)
            detail = "<small>"+html.escape(support)+"</small>"
        elif type(value) in (int,float) and (type(value) is int or math.isfinite(value)) and value>=0:
            display, detail = str(value), ""
        else:
            raise ValueError("finite nonnegative numeric value or rate counts required")
        cards.append("<div class='card'><dt>"+html.escape(name)+"</dt><dd>"+html.escape(display)+detail+"</dd></div>")
    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Evaluation snapshot</title>
<style>
:root{color-scheme:dark;background:#101820;color:#e6f1f7;font:16px system-ui,sans-serif}
body{margin:0}main{max-width:960px;margin:auto;padding:clamp(1rem,4vw,3rem)}
h1{font-size:clamp(1.7rem,4vw,2.6rem);letter-spacing:-.04em;margin-bottom:.25rem}
p{color:#afc5d1;line-height:1.5}
dl{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:1rem;margin-top:2rem}
.card{padding:1.3rem;border:1px solid #33505c;border-radius:1rem;background:#192c35;overflow-wrap:anywhere}
dt{color:#b7cdd5;font-size:1rem}dd{margin:.75rem 0 0;font-size:clamp(1.6rem,4vw,2rem);font-weight:650;color:#b2f5d3;font-variant-numeric:tabular-nums}
small{display:block;font-size:.85rem;font-weight:400;color:#afc5d1;margin-top:.4rem}
</style></head><body><main><h1>Evaluation snapshot</h1>
<p>Values from the supplied offline metrics file. No automatic quality claim or inferred units.</p><dl>"""+ "".join(cards)+"</dl></main></body></html>\n"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("metrics")
    p.add_argument("output")
    args=p.parse_args()
    try:
        data=json.loads(Path(args.metrics).read_text(encoding="utf-8"))
        page=render(data)
        with open(args.output,"x",encoding="utf-8") as f:
            f.write(page)
    except (OSError,ValueError) as e:
        p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
