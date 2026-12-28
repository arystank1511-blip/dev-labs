"""Reproduce offline support triage evaluation and an interactive HTML report.

Lexical ranks are recomputed; E5 is a saved actual full-ranking capture.
Explicit candidate scope is human-labeled. No actual helpdesk action is
executed or external request made. Output directory must not exist.
"""
import argparse
import json
from html import escape
from pathlib import Path

from bm25_search import read,search
from support_policy import decide
from support_triage_eval import evaluate,metadata_control

ROOT=Path(__file__).resolve().parent


def render(reports,controls,corpus,actions):
    def e(v):return escape(str(v))
    def val(v):return e(v) if v is not None else "—"
    summaries=[];details=[];perturbed=[]
    for name,report in reports.items():
        for stage in ("raw","filtered"):
            r=report[stage]
            summaries.append(f'<tr><th scope="row">{e(name)}</th><td>{e(stage)}</td><td>{r["hit1"]}/{r["relevance_cases"]}</td><td>{r["hitk"]}/{r["relevance_cases"]}</td><td>{r["correct"]}/{r["cases"]}</td><td>{r["incorrect_recommendations"]}</td></tr>')
            for row in r["details"]:
                evidence=", ".join(f"{e(k)}: {e(', '.join(v))}" for k,v in row["evidence"].items()) or "None"
                excluded="; ".join(f"{e(k)}: {e(', '.join(v))}" for k,v in row["excluded"].items()) or "None"
                decision=e(row["decision"])+(f" · {e(row['action'])}" if row["action"] else "")
                css="good" if row["correct"] else "bad"
                details.append(f'<tr data-method="{e(name)}" data-stage="{e(stage)}" data-language="{e(row["language"])}"><td>{e(name)} / {e(stage)}</td><td>{e(row["text"])}</td><td>{e(", ".join(row["ranked"])) or "None"}</td><td>{e(row["expected"])} · {val(row["expected_action"])}</td><td class="{css}">{decision}</td><td>{evidence}<small>{excluded}</small></td></tr>')
        for item in report["metadata_control"]:
            perturbed.append(f'<tr><th scope="row">{e(name)}</th><td>{e(item["field"])}</td><td>{item["correct"]}/{item["cases"]}</td><td>{item["wrong_recommendations"]}</td></tr>')
    control_rows="".join(f'<tr><th scope="row">{e(r["id"])}</th><td>{e(r["decision"])}</td><td>{val(r["action"])}</td></tr>' for r in controls)
    docs="".join(f'<details><summary>{e(r["id"])} · {e(r["state"])} · v{r["version"]} · {e(r["platform"])}</summary><p>{e(r["text"])}</p></details>' for r in corpus)
    action_rows="".join(f'<li><b>{e(r["id"])}</b> · {e(r["disposition"])}<span>{e(r["description"])}</span></li>' for r in actions)
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dev Labs | Support triage</title><style>
:root{--ink:#132338;--muted:#485b70;--line:#dce5ef;--blue:#173c80;--accent:#a9d8fc;--bg:#f2f6fb;--good:#067447;--bad:#a22b1e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}
main{max-width:1260px;margin:auto;padding:24px 18px 52px}header{background:linear-gradient(125deg,#122b51,#204f84);color:white;padding:30px;border-radius:20px}
.tag{font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--accent);font-weight:700}h1{font-size:clamp(30px,5.5vw,58px);line-height:1.05;letter-spacing:-.045em;margin:12px 0}h2{font-size:21px;margin:0 0 12px}p{color:var(--muted)}header p{color:#e2efff;max-width:790px}
section{background:white;border:1px solid var(--line);border-radius:15px;padding:20px;margin-top:18px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:560px}td,th{text-align:left;padding:10px;border-bottom:1px solid var(--line);vertical-align:top}thead th{background:#eaf1f9;font-size:12px;color:#254365}.good{color:var(--good);font-weight:700}.bad{color:var(--bad);font-weight:700}
small,li span{display:block;color:var(--muted);padding-top:4px}label{display:inline-flex;gap:7px;align-items:center;font-weight:600}select{font:inherit;border:1px solid #8da4bd;border-radius:6px;padding:6px 10px;background:white}select:focus-visible,summary:focus-visible{outline:3px solid #6c9fea;outline-offset:2px}.filters{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:12px;align-items:center}details{border-bottom:1px solid var(--line);padding:7px 0}summary{cursor:pointer;font-weight:650}li{margin:8px 0}[hidden]{display:none}
@media(max-width:780px){.grid{grid-template-columns:1fr}header{padding:22px}}
</style><main><header><div class="tag">Dev Labs · Offline support evaluation</div><h1>Retrieve first.<br>Recommend carefully.</h1><p>NoteDock is fictional. Nine source records and 16 RU/KK tickets test relevance, current scope, missing evidence and action boundaries. Source metadata is manually supplied; the model only produces ranks. No actions execute.</p></header>
<section><h2>Retrieval vs. decision</h2><div class="scroll"><table><thead><tr><th>Method</th><th>Candidate selection</th><th>Hit@1</th><th>Hit@3</th><th>Correct policy</th><th>Wrong recommendations</th></tr></thead><tbody>"""+ "".join(summaries)+"""</tbody></table></div><p>Hit denominators exclude cases with no eligible source. Policy denominators include all tickets. Filtering operates on the full rank capture before k=3; not a learned reranker or an actual index authorization layer.</p></section>
<section><h2>Inspect each decision</h2><div class="filters"><label>Method <select id="method"><option value="">All</option><option>word</option><option>char3</option><option>e5</option></select></label><label>Selection <select id="stage"><option value="">All</option><option>raw</option><option>filtered</option></select></label><label>Language <select id="language"><option value="">All</option><option>ru</option><option>kk</option></select></label><span id="count" role="status" aria-live="polite"></span></div><div class="scroll"><table><thead><tr><th>Ranker / selection</th><th>Ticket</th><th>Ranked IDs</th><th>Expected</th><th>Decision</th><th>Evidence / excluded</th></tr></thead><tbody id="rows">"""+ "".join(details)+"""</tbody></table></div></section>
<div class="grid"><section><h2>Metadata stress control</h2><div class="scroll"><table><thead><tr><th>Method</th><th>Corrupted field</th><th>Correct</th><th>Wrong actions</th></tr></thead><tbody>"""+ "".join(perturbed)+"""</tbody></table></div><p>Change one manually supplied field while retaining the original ticket and expected outcome. Wrong metadata can still select valid evidence for the wrong user request. Not an extraction accuracy measurement.</p></section>
<section><h2>Manual safety controls</h2><div class="scroll"><table><thead><tr><th>Case</th><th>Decision</th><th>Action ID</th></tr></thead><tbody>"""+control_rows+"""</tbody></table></div><p>Confirm means explain proposed change and await consent. Escalate does not contact anyone. Unknown and clarify do not invent an answer.</p></section></div>
<div class="grid"><section><h2>Knowledge base</h2>"""+docs+"""</section><section><h2>Action catalog</h2><ul>"""+action_rows+"""</ul></section></div><p>This selected regression fixture does not establish model-wide quality or production behavior.</p></main>
<script>const fields=["method","stage","language"].map(x=>document.getElementById(x));function filter(){let n=0;for(const row of document.querySelectorAll("#rows tr")){row.hidden=fields.some(f=>f.value&&row.dataset[f.id]!==f.value);if(!row.hidden)n++}document.getElementById("count").textContent=n+" rows"}fields.forEach(f=>f.addEventListener("change",filter));filter();</script></html>"""


def run(output,root=ROOT):
    root=Path(root);output=Path(output);fixture=root/"fixtures/support-triage"
    c,q,a,controls=[read(fixture/n) for n in ("corpus.jsonl","queries.jsonl","actions.jsonl","controls.jsonl")]
    rankings=dict(word=search(c,q,len(c)),char3=search(c,q,len(c),mode="char3"),
                  e5=read(root/"results/e5-support-2026-12-28/rankings.jsonl"))
    report={name:dict(raw=evaluate(c,q,a,r),filtered=evaluate(c,q,a,r,eligible=True),metadata_control=metadata_control(c,q,a,r)) for name,r in rankings.items()}
    manual=decide(c,a,controls)
    for expected,actual in zip(controls,manual):
        if (expected["expected"],expected["action"])!=(actual["decision"],actual["action"]):raise ValueError("control failure")
    html=render(report,manual,c,a)
    output.mkdir()
    (output/"index.html").write_text(html,encoding="utf-8")
    (output/"comparison.json").write_text(json.dumps(dict(methods=report,controls=manual),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output");a=p.parse_args()
    try:r=run(a.output)
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(f"E5 raw: {r['e5']['raw']['correct']}/16 decisions; supplied-scope shortlist: {r['e5']['filtered']['correct']}/16. No action executed.")


if __name__=="__main__":main()
