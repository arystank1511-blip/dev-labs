"""Generate a self-contained RU/KK decision audit from the synthetic challenge."""
import argparse
import html
import json
from pathlib import Path
from bm25_search import read
from scope_trust_eval import evaluate


def esc(value):
    return html.escape(str(value), quote=True)


def render(report):
    cards=[];rows=[]
    for method,section in report["methods"].items():
        s=section["summary"]
        cards.append(f'<article><h2>{esc(method)}</h2><strong>{s["exact"]}/{s["cases"]}</strong><p>Wrong recommendations: {s["wrong_recommendations"]}<br>Needless questions: {s["needless_questions"]}<br>Missed questions: {s["missed_questions"]}</p></article>')
        for r in section["details"]:
            status="exact" if r["exact"] else "error"
            obs=", ".join(f'{o["field"]}={o["value"]} ({o["source"]})' for o in r["observations"]) or "None"
            expected=f'{r["expected"]} {r["expected_action"] or ""} {", ".join(r["expected_fields"])}'
            actual=f'{r["decision"]} {r["action"] or ""} {", ".join(r["question_fields"])}'
            rows.append(f'<tr data-method="{esc(method)}" data-lang="{esc(r["language"])}" data-status="{status}"><td>{esc(method)}<br>{esc(r["id"])}</td><td>{esc(r["text"])}<small>{esc(obs)}</small></td><td>{esc(expected)}</td><td>{esc(actual)}</td><td class="{status}">{status}</td></tr>')
    return '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PaperNest scope provenance audit</title><style>
*{box-sizing:border-box}body{font:16px system-ui,sans-serif;margin:0;background:#f4f6fa;color:#162335}
main{max-width:1200px;margin:auto;padding:32px 18px}header p{max-width:74ch;line-height:1.6}
h1{font-size:clamp(25px,4vw,40px);margin-bottom:4px}h2{font-size:16px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}
article{background:white;border:1px solid #dce3ee;border-radius:12px;padding:18px}
strong{font-size:32px;color:#253f9d}article p{line-height:1.6}
.controls{display:flex;gap:12px;flex-wrap:wrap;align-items:end;margin:24px 0 12px}
label{display:grid;gap:4px}select{font:inherit;padding:8px;border:1px solid #8a98ad;border-radius:6px;background:white}
.wrap{overflow:auto;background:white;border:1px solid #dce3ee;border-radius:10px}
table{border-collapse:collapse;width:100%;min-width:720px}th,td{text-align:left;vertical-align:top;padding:12px;border-bottom:1px solid #dce3ee;line-height:1.45}
th{background:#e4eaff}small{display:block;color:#43546c;margin-top:8px}.error{color:#9a3412;font-weight:bold}.exact{color:#166534;font-weight:bold}
</style><main><header><h1>Support scope provenance</h1><p>PaperNest is fictional. 24 synthetic RU/KK tickets; all documents supplied as candidates. Intent family and device observations are given, not inferred. No live action is executed. Test author and rule author are the same; this is a diagnostic, not independent validation.</p></header>
<div class="cards">'''+''.join(cards)+'''</div><div class="controls">
<label>Method <select id="method"><option value="">All</option><option>text_first</option><option>structured_first</option><option>provenance</option></select></label>
<label>Language <select id="lang"><option value="">All</option><option>ru</option><option>kk</option></select></label>
<label>Outcome <select id="status"><option value="">All</option><option>error</option><option>exact</option></select></label>
<p id="count" aria-live="polite"></p></div><div class="wrap"><table><thead><tr><th>Method / case</th><th>Ticket / observations</th><th>Expected</th><th>Actual</th><th>Outcome</th></tr></thead><tbody>'''+''.join(rows)+'''</tbody></table></div><p>Question fields are shown alongside decisions. A correct refusal is different from a wrong recommendation. Negated or historical hints can cause unnecessary questions, and implicit platform mentions can be missed.</p></main>
<script>const names=["method","lang","status"], filters=names.map(n=>document.getElementById(n)), rows=[...document.querySelectorAll("tbody tr")];function update(){let count=0;for(const row of rows){row.hidden=!filters.every((f,i)=>!f.value||f.value===row.dataset[names[i]]);if(!row.hidden)count++;}document.getElementById("count").textContent=count+" rows";}filters.forEach(f=>f.addEventListener("change",update));update();</script></html>'''


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output");a=p.parse_args()
    root=Path(__file__).parent/"fixtures/scope-trust";dest=Path(a.output)
    report=evaluate(*[read(root/n) for n in ("corpus.jsonl","actions.jsonl","tickets.jsonl")])
    dest.mkdir(parents=True,exist_ok=False)
    (dest/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (dest/"index.html").write_text(render(report),encoding="utf-8")
    print(dest/"index.html")


if __name__=="__main__":main()
