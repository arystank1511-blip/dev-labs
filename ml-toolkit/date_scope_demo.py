"""Reproduce the date scope lab with offline lexical baselines and saved E5 ranks.

Writes a JSON report and accessible, self-contained HTML evidence explorer to
a new directory. The E5 rankings are a saved actual capture, not live inference;
dates are manually annotated public-source facts, not extracted model answers.
"""
import argparse
import json
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

from bm25_search import read,search
from date_scope_eval import evaluate
from scoped_facts import resolve

ROOT=Path(__file__).resolve().parent


def render(reports,controls,corpus):
    def esc(x):return escape(str(x))
    def value(x):return esc(x) if x is not None else "—"
    docs={d["id"]:d for d in corpus}
    allowed={"www.gov.kz","new.testcenter.kz"}
    def citation(key):
        doc=docs[key]
        u=urlsplit(doc["url"])
        if u.scheme!="https" or u.hostname not in allowed or u.username or u.password:
            raise ValueError("unexpected citation source")
        return f'<a href="{esc(doc["url"])}">{esc(key)}</a>'
    comparison=[]
    for name,r in reports.items():
        n=r["explicit_cases"]
        comparison.append(f'<tr><th scope="row">{esc(name)}</th><td>{r["hit1"]}/{n}</td><td>{r["hitk"]}/{n}</td><td>{r["resolved_correct"]}/{n}</td><td>{r["clarified"]}/{r["ambiguous_cases"]}</td></tr>')
    rows=[]
    for method,r in reports.items():
        for item in r["details"]:
            rank=", ".join(citation(d) for d in item["ranked"]) or "None"
            ev=", ".join(citation(d) for ds in item["evidence"].values() for d in ds) or "None"
            css="pass" if item["correct"] else "fail"
            rows.append(f'<tr data-method="{esc(method)}" data-language="{esc(item["language"])}"><td>{esc(method)}</td><td>{esc(item["text"])}</td><td>{value(item["cycle"])}</td><td>{rank}</td><td>{value(item["naive_value"])}</td><td class="{css}">{esc(item["decision"])}: {value(item["value"])}</td><td>{ev}</td></tr>')
    manual=[]
    for row in controls:
        manual.append(f'<tr><th>{esc(row["id"])}</th><td>{esc(row["decision"])}</td><td>{value(row["value"])}</td></tr>')
    sources="".join(f'<li>{citation(d["id"])} <span>{esc(d["text"])}</span></li>' for d in corpus)
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dev Labs | Date scope</title><style>
:root{color-scheme:light;--bg:#f5f7fb;--ink:#162338;--muted:#4a5b70;--line:#d8e2ec;--ok:#067647;--err:#b42318}
*{box-sizing:border-box}body{font:15px/1.5 system-ui,sans-serif;color:var(--ink);background:var(--bg);margin:0}
main{max-width:1180px;margin:auto;padding:32px 18px}h1{font-size:clamp(32px,5vw,55px);letter-spacing:-.045em;line-height:1.1;margin:.4em 0}h2{margin-top:0}
.eyebrow{text-transform:uppercase;letter-spacing:.12em;color:#245ca6;font-weight:700;font-size:12px}
p{color:var(--muted)}section{background:white;border:1px solid var(--line);border-radius:16px;padding:20px;margin:18px 0;box-shadow:0 4px 16px #223b5610}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;min-width:500px}th,td{text-align:left;padding:11px;border-bottom:1px solid var(--line);vertical-align:top}thead th{background:#edf2f8;font-size:13px}.pass{color:var(--ok);font-weight:650}.fail{color:var(--err);font-weight:650}
a{color:#175eb1;text-decoration-thickness:1px}a:focus,select:focus{outline:3px solid #81b6ef;outline-offset:2px}.filters{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin-bottom:14px}select{font:inherit;background:white;border:1px solid #8192a8;border-radius:6px;padding:6px 12px}li{margin:9px 0}li span{display:block;color:var(--muted)}[hidden]{display:none}
</style><main><div class="eyebrow">Dev Labs · Retrieval evaluation</div><h1>Same topic. Different year.</h1><p>Five public-source paraphrases, six bilingual queries. Retrieval is not proof of a date. The scoped answer uses a narrow rule parser and manually annotated evidence, not neural extraction.</p>
<section><h2>Method comparison at k = 3</h2><div class="scroll"><table><thead><tr><th>Method</th><th>Same-cycle hit@1</th><th>Same-cycle hit@3</th><th>Scoped correct</th><th>Clarified</th></tr></thead><tbody>"""+ "".join(comparison)+"""</tbody></table></div><p>Explicit requests and ambiguous requests have separate denominators. E5 uses a saved CPU model capture.</p></section>
<section><h2>Inspect results</h2><div class="filters"><label>Method <select id="method"><option value="">All</option><option>word</option><option>char3</option><option>e5</option></select></label><label>Language <select id="language"><option value="">All</option><option>ru</option><option>kk</option></select></label><span id="count" role="status" aria-live="polite"></span></div><div class="scroll"><table><thead><tr><th>Method</th><th>Question</th><th>Exam year</th><th>Ranked sources</th><th>Top source value</th><th>Scoped decision</th><th>Evidence</th></tr></thead><tbody id="details">"""+ "".join(rows)+"""</tbody></table></div></section>
<section><h2>Manual evidence controls</h2><div class="scroll"><table><thead><tr><th>Case</th><th>Decision</th><th>Value</th></tr></thead><tbody>"""+ "".join(manual)+"""</tbody></table></div></section><section><h2>Public source paraphrases</h2><ul>"""+sources+"""</ul><p>Historical regression, not live registration advice. Results from one source family do not establish model-wide quality.</p></section></main>
<script>const method=document.getElementById("method"),lang=document.getElementById("language"),count=document.getElementById("count");function filter(){let n=0;for(const row of document.querySelectorAll("#details tr")){row.hidden=!!((method.value&&row.dataset.method!==method.value)||(lang.value&&row.dataset.language!==lang.value));if(!row.hidden)n++}count.textContent=n+" rows"}method.addEventListener("change",filter);lang.addEventListener("change",filter);filter();</script></html>"""


def run(output,root=ROOT):
    root=Path(root);output=Path(output);fixture=root/"fixtures/date-scope"
    corpus,evidence,queries,controls=[read(fixture/name) for name in ("corpus.jsonl","evidence.jsonl","queries.jsonl","controls.jsonl")]
    runs=dict(word=search(corpus,queries,3),char3=search(corpus,queries,3,mode="char3"),
              e5=read(root/"results/e5-date-scope-2026-12-27/rankings.jsonl"))
    report={method:evaluate(corpus,evidence,queries,rankings) for method,rankings in runs.items()}
    manual=resolve(evidence,controls)
    for case,row in zip(controls,manual):
        if (case["expected_decision"],case["expected"])!=(row["decision"],row["value"]):
            raise ValueError("manual evidence control failed")
    html=render(report,manual,corpus)
    output.mkdir()
    (output/"comparison.json").write_text(json.dumps(dict(runs=report,controls=manual),indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    (output/"index.html").write_text(html,encoding="utf-8")
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output",type=Path);a=p.parse_args()
    try:r=run(a.output)
    except (OSError,ValueError,TypeError,KeyError,AttributeError) as exc:p.exit(2,f"{exc}\n")
    print(f"Char3 top-1: {r['char3']['hit1']}/{r['char3']['explicit_cases']}; scoped correct at k=3: {r['char3']['resolved_correct']}/{r['char3']['explicit_cases']}")


if __name__=="__main__":main()
