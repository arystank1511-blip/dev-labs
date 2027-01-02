"""Portable local HTML report for a fictional job schedule."""
import argparse
from html import escape
import json
from pathlib import Path

def label(value):
    if value is None:return "Unknown"
    if isinstance(value,bool):return "Yes" if value else "No"
    return escape(str(value))

def html(report):
    events={s["slot_id"]:s for s in report["effects"]["slots"]}
    issues={}
    for i in report["triage"]["issues"]:
        issues.setdefault(i["slot_id"],[]).append(i["kind"])
    rows=[]
    for slot in report["coverage"]["slots"]:
        key=slot["slot_id"];effect=events[key]
        values=[slot["local"],slot["status"],slot["attempts"],slot["start_delay_seconds"],
                effect["due_count"],effect["recorded_count"],", ".join(issues.get(key,[])) or "None"]
        rows.append("<tr>"+"".join(f"<td>{label(v)}</td>" for v in values)+"</tr>")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Job audit</title><style>
:root{font:16px system-ui;color:#142b38;background:#f1f6f7}main{max-width:1000px;margin:40px auto;padding:16px}
h1{font-size:2.3rem;letter-spacing:-.04em}.card{background:white;border:1px solid #d2e1e5;border-radius:14px;padding:18px;margin:16px 0}
.table{overflow-x:auto}table{width:100%;border-collapse:collapse;min-width:720px}td,th{padding:10px;text-align:left;border-bottom:1px solid #d2e1e5}th{background:#e5eff1}
.note{color:#426071}code{overflow-wrap:anywhere}
</style><main><p>DEV LABS / JOB MONITORING</p><h1>Schedule evidence audit</h1>
<p class="note">A fictional fixture. Successful execution does not prove external delivery.</p>
<section class="card"><h2>As of """+label(report["coverage"]["as_of"])+"""</h2><p>Slot statuses: <code>"""+label(report["coverage"]["counts"])+"""</code></p></section>
<section class="card"><h2>Expected slots and recorded evidence</h2><div class="table"><table><thead><tr><th>Local time</th><th>Status</th><th>Attempts</th><th>Start delay, s</th><th>Due</th><th>Recorded effects</th><th>Evidence issues</th></tr></thead><tbody>"""+''.join(rows)+"""</tbody></table></div>
<p class="note">Unknown due count is not zero. Receipts are recorded evidence only. No job dispatch or network call.</p></section>
<section class="card"><h2>Unmatched evidence</h2><p>"""+label(", ".join(issues.get(None,[])) or "None")+"""</p></section></main></html>"""

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report");p.add_argument("output");a=p.parse_args()
    report=json.loads(Path(a.report).read_text(encoding="utf-8"))
    with Path(a.output).open("x",encoding="utf-8") as file:file.write(html(report))
if __name__=="__main__":main()
