"""Render the transcript comparison report as a portable review dashboard.

Input JSON from transcript_retrieval_demo.py; output a new HTML file.
Summary compares denominators and per-case losses, with factual availability
separate from location. No external assets, JS, inference or network access.
"""
import argparse
import html
import json
from pathlib import Path


def esc(value):return html.escape(str(value),quote=True)


def count(row,key,denominator):
    n,d=row[key],row[denominator]
    if type(n) is not int or type(d) is not int or not 0<=n<=d:
        raise ValueError("invalid count or denominator")
    return f"{n}/{d}"


def pair(a,b,key,denominator):
    return f'<span class="mono">{count(a,key,denominator)} <span class="arrow">→</span> {count(b,key,denominator)}</span>'


def badge(ok):
    if type(ok) is not bool:raise ValueError("boolean outcome required")
    return '<span class="pass">yes</span>' if ok else '<span class="fail">no</span>'


def render(report):
    if report.get("capture_kind")!="handwritten_transcript_perturbations_not_asr":
        raise ValueError("expected synthetic transcript comparison")
    configs=report["configurations"]
    if not isinstance(configs,dict) or not configs:raise ValueError("configurations required")
    rows=[];panels=[]
    for name,cfg in configs.items():
        ref,hyp=(cfg["captures"][kind] for kind in ("reference","hypothesis"))
        a,b=ref["summary"],hyp["summary"]
        label=f'{esc(cfg["mode"])} · {esc(cfg["size"])} segment(s)'
        rows.append(f'<tr><th>{label}</th><td>{pair(a,b,"location_hits","queries")}</td>'
                    f'<td>{pair(a,b,"complete_facts","queries")}</td>'
                    f'<td>{pair(a,b,"retrieved_retained","required_facts")}</td>'
                    f'<td>{pair(a,b,"global_retained","required_facts")}</td></tr>')
        baseline={r["id"]:r for r in ref["details"]}
        current={r["id"]:r for r in hyp["details"]}
        if (len(baseline)!=len(ref["details"]) or len(current)!=len(hyp["details"]) or baseline.keys()!=current.keys()):
            raise ValueError("reference and hypothesis detail IDs must align")
        cases=[]
        for key,item in current.items():
            pre=baseline[key]
            facts="".join(f'<li><strong>{esc(f["id"])}</strong> · global {esc(f["global"])} · '
                          f'retrieved {esc(f["retrieved"])}'
                          f'{(" · "+esc(f["attribution"])) if f["attribution"] else ""}</li>' for f in item["facts"])
            cases.append(f'<tr><th>{esc(key)} <small>{esc(item["language"])}</small></th>'
                         f'<td>{badge(pre["location_hit"])} → {badge(item["location_hit"])}</td>'
                         f'<td>{badge(pre["complete_facts"])} → {badge(item["complete_facts"])}</td>'
                         f'<td><ul>{facts}</ul></td></tr>')
        panels.append(f'<details><summary>{label}: {esc(name)}</summary><div class="scroll"><table>'
                      '<thead><tr><th>Case</th><th>Location</th><th>Complete</th><th>Hypothesis evidence</th></tr></thead>'
                      f'<tbody>{"".join(cases)}</tbody></table></div></details>')
    errors=report["transcript_errors"]["overall"]["word"]
    er=count(errors,"errors","reference_units") if errors["errors"]<=errors["reference_units"] else f'{esc(errors["errors"])}/{esc(errors["reference_units"])}'
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Transcript retrieval review</title><style>
:root{color-scheme:light;--ink:#172938;--blue:#245c78;--line:#dbe3e8;--muted:#506777}
*{box-sizing:border-box}body{margin:0;background:#f4f7fa;color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:1120px;margin:auto;padding:40px 24px 64px}h1{font-size:clamp(26px,4vw,42px);letter-spacing:-.04em;margin:10px 0}
h2{font-size:20px;margin-top:30px}.tag{color:var(--blue);font-weight:700;letter-spacing:.09em;font-size:12px;text-transform:uppercase}
p{max-width:76ch;color:var(--muted)}.scroll{overflow-x:auto;background:white;border:1px solid var(--line);border-radius:10px}
table{width:100%;border-collapse:collapse;text-align:left;min-width:630px}th,td{padding:12px 16px;border-bottom:1px solid var(--line);vertical-align:top}
thead th{font-size:13px;text-transform:uppercase;background:#edf3f6}tbody tr:last-child>*{border-bottom:none}.mono{font:600 15px ui-monospace,monospace;white-space:nowrap}
.arrow,small{color:var(--muted)}details{margin:12px 0;background:#fff;border:1px solid var(--line);border-radius:8px}
summary{padding:14px 16px;font-weight:700;cursor:pointer}details .scroll{border:0;border-radius:0 0 8px 8px}ul{padding-left:20px;margin:0}
.pass,.fail{font-weight:700}.pass{color:#116340}.fail{color:#a12832}small{display:block}
</style><main><div class="tag">Offline synthetic regression</div><h1>Transcript retrieval review</h1>
<p>Handwritten reference and corrupted transcripts; actual lexical retrieval, no ASR inference or generated answers. Counts show reference → hypothesis. Location alone does not establish factual support.</p>
""" + f'<p>Recorded transcript word edits: <strong>{er}</strong>. This measures the artificial input perturbations.</p><h2>Configuration comparison</h2><div class="scroll"><table><thead><tr><th>Method &amp; window</th><th>Location hits</th><th>Complete facts</th><th>Retrieved facts</th><th>Global facts</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div><h2>Inspect each configuration</h2>{"".join(panels)}</main></html>'


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report");p.add_argument("output",type=Path);a=p.parse_args()
    try:
        with open(a.report,encoding="utf-8") as f:page=render(json.load(f))
        with a.output.open("x",encoding="utf-8") as f:f.write(page)
    except (OSError,ValueError,KeyError,AttributeError,TypeError) as exc:p.exit(2,f"{exc}\n")


if __name__=="__main__":main()
