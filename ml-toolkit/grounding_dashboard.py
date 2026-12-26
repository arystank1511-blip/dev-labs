"""Render a portable comparison of retrieval relevance versus claim grounding.

Consumes compare_grounded_runs JSON. The static script filters query rows
by ID and unresolved claims. All report text is escaped and no data enters
the script. No network dependencies or generated semantic conclusions.
"""
import argparse
import html
import json
from pathlib import Path


def e(v):return html.escape(str(v),quote=True)


def render(report):
    runs,details=report.get("runs"),report.get("details")
    if not isinstance(runs,dict) or len(runs)<2 or not isinstance(details,list) or not details:
        raise ValueError("aligned comparison report required")
    names=list(runs)
    cards=[]
    for n,r in runs.items():
        counts=r["grounding"]["claim_counts"]
        total=sum(counts.values())
        cards.append(f"<article><h2>{e(n)}</h2><strong>{e(r['hitk'])}/{e(r['relevance_cases'])}</strong>"
                     f"<small>Relevant hit @ {e(report['k'])}</small><p>{e(r['resolved_claims'])}/{e(total)} claims resolved</p>"
                     f"<p>{e(r['no_relevance_with_candidates'])}/{e(r['no_relevance_cases'])} no-evidence queries with candidates</p></article>")
    rows=[];seen=set()
    for d in details:
        key=d.get("id");arms=d.get("arms")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(arms,dict) or set(arms)!=set(names):
            raise ValueError("unique aligned case IDs required")
        seen.add(key);cells=[];unresolved=False
        for n in names:
            r=arms[n];state=r["grounding"]["claims"]
            if not isinstance(state,dict) or not state:raise ValueError("claim map required")
            hit="Not applicable" if r["hitk"] is None else "Retrieved" if r["hitk"] else "Missed"
            claims=[]
            for claim,value in state.items():
                status=value.get("status")
                if status not in ("supported","contradicted","unknown","conflict"):raise ValueError("unknown claim status")
                unresolved|=status in ("unknown","conflict")
                ids=value.get("support",[])+value.get("contradiction",[])
                claims.append(f'<li><span class="{status}">{e(status)}</span> {e(claim)}'
                              f'<small>{e(", ".join(ids))}</small></li>')
            candidates=" · ".join(e(x) for x in r["ranked"]) or "None"
            cells.append(f'<td><b>{hit}</b><small>{candidates}</small><ul>{"".join(claims)}</ul></td>')
        rows.append(f'<tr data-key="{e(key)}" data-unresolved="{str(unresolved).lower()}"><th scope="row">{e(key)}</th>'
                    +"".join(cells)+"</tr>")
    header="".join(f"<th scope='col'>{e(n)}</th>" for n in names)
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Grounding lab</title><style>
:root{font-family:system-ui,sans-serif;background:#f3f6fa;color:#17223b}body{max-width:1350px;margin:auto;padding:32px 18px}
h1{font-size:clamp(1.8rem,4vw,2.8rem);margin:0}p,small{color:#475675;line-height:1.45}
.cards{display:flex;gap:12px;flex-wrap:wrap}article{flex:1;min-width:210px;padding:16px;background:#fff;border:1px solid #d4deee;border-radius:12px}
article h2{margin:0;font-size:1.05rem;color:#4156a0}article strong{font-size:2rem}small{display:block;overflow-wrap:anywhere}
.controls{display:flex;gap:18px;flex-wrap:wrap;margin:25px 0}label{display:flex;gap:7px;align-items:center}input{font:inherit;padding:7px}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;min-width:850px;background:white}th,td{padding:12px;border-bottom:1px solid #dce4ef;text-align:left;vertical-align:top}
thead{background:#1d356d;color:white}ul{list-style:none;margin:10px 0;padding:0}li{margin:9px 0}.supported,.contradicted,.unknown,.conflict{display:inline-block;font-size:.8rem;font-weight:650;border-radius:6px;padding:3px 7px}
.supported{background:#d8f4e2;color:#19663e}.contradicted{background:#dce7ff;color:#214b99}.unknown{background:#fff1c5;color:#704e00}.conflict{background:#fddfdf;color:#952926}
</style><main><h1>Grounding lab</h1><p>Retrieval hit and claim evidence are separate. A relevant notice may explicitly contradict a proposition. Unknown is not a negative fact.</p>
<section class="cards">"""+ "".join(cards)+"""</section>
<div class="controls"><label>Find query <input id="search" type="search"></label><label><input type="checkbox" id="only"> Only cases with unresolved claims</label></div>
<p id="visible" role="status" aria-live="polite"></p><div class="scroll"><table><thead><tr><th scope="col">Case</th>"""+header+"""</tr></thead><tbody>"""+ "".join(rows)+"""</tbody></table></div><p>Counts summarize the complete saved fixture, not the filtered rows. Annotation-derived, not a generated answer evaluation.</p></main>
<script>
const search=document.getElementById('search'),only=document.getElementById('only'),rows=Array.from(document.querySelectorAll('tbody tr'));
function filter(){const query=search.value.trim().toLowerCase();let count=0;for(const row of rows){row.hidden=!!((query&&!row.dataset.key.toLowerCase().includes(query))||(only.checked&&row.dataset.unresolved!=='true'));if(!row.hidden)count++;}
document.getElementById('visible').textContent=count+' of '+rows.length+' cases';}
search.addEventListener('input',filter);only.addEventListener('change',filter);filter();
</script></html>"""


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("report",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    try:
        page=render(json.loads(a.report.read_text(encoding="utf-8")))
        with a.output.open("x",encoding="utf-8") as f:f.write(page)
    except (OSError,ValueError,AttributeError,KeyError,TypeError) as ex:p.exit(2,f"{ex}\n")


if __name__=="__main__":main()
