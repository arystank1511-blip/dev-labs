"""Render a portable telemetry quality / incident comparison from replay JSON."""
import argparse
import html
import json
from pathlib import Path


def h(value):
    return html.escape(str(value),quote=True)


def render(report):
    cards=[];timelines=[];episodes=[]
    labels={"ok":"Measured","fault":"Sensor fault","conflict":"Conflicting duplicate","missing":"Missing","pending":"Pending","deviation":"Deviation"}
    color={"ok":"#b9e6cf","fault":"#f2c780","conflict":"#d0bbff","missing":"#d7dce5","pending":"#e8edf4","deviation":"#ef9390"}
    for phase,data in report["phases"].items():
        counts=data["counts"]
        total=sum(r["expected_due"] for r in counts.values());measured=sum(r["measured"] for r in counts.values())
        cards.append(f'<article><span>{h(phase.title())} view</span><strong>{measured}/{total}</strong><p>measured / due slots<br>{h(data["replays"])} replay(s) · {len(data["quarantined"])} conflicts · {len(data["off_grid"])} off-grid</p></article>')
        for sensor,c in counts.items():
            blocks=[]
            for r in data["slots"]:
                if r["sensor"]!=sensor:continue
                status="deviation" if r["anomaly"] else r["state"]
                label=f'{r["at"]}: {labels[status]}'+(f', {r["value"]} °C' if r["value"] is not None else "")
                blocks.append(f'<div class="slot" style="--slot:{color[status]}" title="{h(label)}" aria-label="{h(label)}"><b>{h(r["at"][11:16])}</b><span>{h(r["value"] if r["value"] is not None else labels[status])}</span></div>')
            timelines.append(f'<section data-phase="{h(phase)}"><h3>{h(phase.title())} · {h(sensor)}</h3><div class="grid">{"".join(blocks)}</div></section>')
        for e in data["episodes"]:
            episodes.append(f'<tr data-phase="{h(phase)}"><td>{h(phase)}</td><td>{h(e["sensor"])}</td><td>{h(labels[e["kind"]])}</td><td>{h(e["start"])}</td><td>{h(e["end_exclusive"])}</td><td>{h(e["slots"])}</td></tr>')
    legend="".join(f'<span><i style="background:{color[k]}"></i>{h(v)}</span>' for k,v in labels.items())
    changes="".join(f'<li>{h(r["sensor"])} {h(r["at"])}: {h(r["early_state"])} / {h(r["early_score"])} → {h(r["late_state"])} / {h(r["late_score"])}</li>' for r in report["changed_slots"]) or "<li>None</li>"
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Telemetry replay</title>
<style>
*{box-sizing:border-box}body{font:16px system-ui,sans-serif;background:#f1f5f8;color:#18323c;margin:0}main{max-width:1220px;margin:auto;padding:30px 18px}
h1{font-size:clamp(30px,5vw,48px);margin:8px 0}h2{margin:28px 0 12px}header p{max-width:75ch;line-height:1.6}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(245px,1fr));gap:12px}
article{background:white;border:1px solid #d4e0e5;padding:18px;border-radius:14px}strong{display:block;font-size:42px;color:#125a59}article p{line-height:1.5}
.legend{display:flex;gap:12px;flex-wrap:wrap;margin:12px 0}i{display:inline-block;width:13px;height:13px;border:1px solid #687880;margin-right:5px}
section{background:white;padding:16px;border-radius:10px;margin:12px 0}h3{margin:0 0 10px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(82px,1fr));gap:6px}.slot{background:var(--slot);padding:9px 6px;border-radius:6px;min-height:60px;overflow-wrap:anywhere}.slot span{display:block;font-size:12px;margin-top:5px}
table{border-collapse:collapse;width:100%;background:white}td,th{border-bottom:1px solid #dde4e7;padding:10px;text-align:left;white-space:nowrap}.scroll{overflow:auto}select{font:inherit;padding:7px}li{line-height:1.6}[hidden]{display:none!important}
</style><main><header><h1>Telemetry replay</h1><p>Fictional greenhouse · Point-in-time data quality diagnostic. A missing or faulty slot is not a measured zero. Deviations are rolling baseline flags, not confirmed failures. All timestamps UTC.</p></header><div class="cards">'''+''.join(cards)+'''</div><h2>Cadence timeline</h2><label>View <select id="phase"><option value="">Both cutoffs</option><option>early</option><option>late</option></select></label><div class="legend">'''+legend+'''</div>'''+''.join(timelines)+'''<h2>Episodes</h2><div class="scroll"><table><thead><tr><th>View</th><th>Sensor</th><th>Type</th><th>Start</th><th>End (exclusive)</th><th>Slots</th></tr></thead><tbody>'''+''.join(episodes)+'''</tbody></table></div><h2>What changed after late receipts?</h2><ul>'''+changes+'''</ul><p>Late data changes the retrospective view, not what was known earlier.</p></main>
<script>const selector=document.getElementById("phase"),rows=[...document.querySelectorAll("[data-phase]")];selector.addEventListener("change",()=>{for(const row of rows)row.hidden=!!selector.value&&row.dataset.phase!==selector.value;});</script></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report");p.add_argument("html");a=p.parse_args()
    try:
        doc=render(json.loads(Path(a.report).read_text(encoding="utf8")))
        with open(a.html,"x",encoding="utf8") as f:f.write(doc)
    except (OSError,ValueError,KeyError,TypeError) as exc:p.exit(2,f"{exc}\n")


if __name__=="__main__":main()
