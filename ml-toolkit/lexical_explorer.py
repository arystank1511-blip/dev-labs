"""Render a portable interactive lexical comparison explorer from a saved report.

No remote dependencies. All displayed values come from the JSON report.
Filter visible rows by language, category or outcomes. HTML escaping protects
source text; the executable script is static, not interpolated with data.
"""
import argparse
import html
import json
from pathlib import Path
import math


def esc(v):return html.escape(str(v),quote=True)


def render(report):
    k=report.get("k")
    details=report.get("details")
    if type(k) is not int or k<1 or not isinstance(details,list) or not details:
        raise ValueError("comparison report needs positive k and details")
    seen=set();rows=[];langs=set();kinds=set();counts={m:dict(hit=0,total=0,unsupported=0,candidates=0) for m in ("word","char3")}
    for row in details:
        key,text,lang,kind,gold=(row.get(f) for f in ("id","text","language","kind","gold"))
        if any(not isinstance(v,str) or not v.strip() for v in (key,text,lang,kind)) or key in seen:
            raise ValueError("unique IDs and query metadata required")
        if not isinstance(gold,list) or any(not isinstance(d,str) or not d.strip() for d in gold):
            raise ValueError("gold IDs required")
        seen.add(key);langs.add(lang);kinds.add(kind)
        cells=[];hit_flags=[]
        for mode in counts:
            data=row.get("modes",{}).get(mode,{})
            candidates,scores=data.get("ranked"),data.get("scores")
            if (not isinstance(candidates,list) or any(not isinstance(d,str) or not d.strip() for d in candidates)
                    or len(candidates)!=len(set(candidates)) or len(candidates)>k or not isinstance(scores,list) or
                    len(scores)!=len(candidates) or any(type(s) not in (int,float) or not math.isfinite(s) for s in scores)):
                raise ValueError("valid scored ranking required")
            hit=bool(set(gold)&set(candidates))
            if gold:
                counts[mode]["total"]+=1;counts[mode]["hit"]+=hit
                label="Hit" if hit else "Miss"
            else:
                counts[mode]["unsupported"]+=1;counts[mode]["candidates"]+=bool(candidates)
                label="Candidate only" if candidates else "No candidate"
            hit_flags.append(hit)
            listing="".join(f'<li class="{"relevant" if d in gold else ""}">{esc(d)} <span>{s:.3f}</span></li>'
                            for d,s in zip(candidates,scores))
            tier="good" if gold and hit else "warn" if candidates or gold else "neutral"
            cells.append(f'<td><strong class="badge {tier}">{label}</strong><ol>{listing}</ol></td>')
        outcome="unsupported" if not gold else ("improved" if hit_flags==[False,True] else
                    "regressed" if hit_flags==[True,False] else "same")
        rows.append(f'<tr data-language="{esc(lang)}" data-kind="{esc(kind)}" data-outcome="{outcome}">'
                    f'<th scope="row">{esc(text)}<small>{esc(key)} · {esc(lang)} · {esc(kind)}</small>'
                    f'<small>Gold: {esc(", ".join(gold) if gold else "No supporting document")}</small></th>'
                    + "".join(cells)+"</tr>")
    def opts(values):
        return "".join(f'<option value="{esc(v)}">{esc(v)}</option>' for v in sorted(values))
    cards="".join(f'<article><span>{m}</span><strong>{c["hit"]}/{c["total"]}</strong><small>Answerable hits @ {k}</small>'
                  f'<p>Unsupported with candidates: {c["candidates"]}/{c["unsupported"]}</p></article>'
                  for m,c in counts.items())
    return """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lexical retrieval explorer</title>
<style>
:root{font-family:system-ui,sans-serif;color:#18243a;background:#f3f6fb}
body{max-width:1150px;margin:0 auto;padding:30px 20px} h1{margin:0;font-size:clamp(1.6rem,4vw,2.6rem)}
p{line-height:1.5} .intro{color:#45546d;max-width:820px}.cards{display:flex;gap:14px;flex-wrap:wrap}
article{flex:1;min-width:220px;border:1px solid #d6dfed;background:white;border-radius:14px;padding:20px}
article span{color:#3850a4;font-weight:700}article strong{display:block;font-size:2rem;margin:8px 0}
small{display:block;color:#45546d;font-weight:400;margin-top:5px}.controls{display:flex;gap:14px;flex-wrap:wrap;margin:26px 0 12px}
label{display:grid;gap:5px;font-weight:600}select{font:inherit;background:white;padding:8px;border:1px solid #8c99af;border-radius:7px}
table{width:100%;border-collapse:collapse;background:white;border-radius:12px;overflow:hidden}th,td{text-align:left;vertical-align:top;padding:15px;border-bottom:1px solid #dce3ee}thead{background:#253c78;color:white}
tbody th{width:42%}.badge{display:inline-block;border-radius:7px;padding:4px 9px;font-size:.85rem}
.good{background:#d9f3e4;color:#145d35}.warn{background:#ffebc6;color:#744900}.neutral{background:#e8ebf2;color:#40516e}
ol{padding-left:1.3rem;margin:8px 0}li{margin:6px 0;word-break:break-word}li span{color:#526077;font-variant-numeric:tabular-nums}.relevant{font-weight:700;color:#145d35}
.scroll{overflow-x:auto}table{min-width:660px}footer{font-size:.9rem;color:#45546d;margin:20px 0}
</style><main><h1>Lexical retrieval explorer</h1><p class="intro">Compare word and character-trigram ranking. Positive candidates are not proofs of answerability. Counts use the complete saved dataset; filtering only changes rows.</p>
<section class="cards">"""+cards+"""</section><div class="controls">
<label>Language<select id="lang"><option value="">All</option>"""+opts(langs)+"""</select></label>
<label>Category<select id="kind"><option value="">All</option>"""+opts(kinds)+"""</select></label>
<label>Outcome<select id="outcome"><option value="">All</option><option value="improved">Char3 improved</option><option value="regressed">Char3 regressed</option><option value="same">Same hit outcome</option><option value="unsupported">Unsupported</option></select></label>
</div><p id="visible" role="status" aria-live="polite">"""+str(len(rows))+""" queries</p>
<div class="scroll"><table><thead><tr><th scope="col">Query / gold</th><th scope="col">Word BM25</th><th scope="col">Char3 BM25</th></tr></thead><tbody>"""+ "".join(rows)+"""</tbody></table></div>
<footer>Lexical scores are not probabilities; do not compare scores across tokenizers as confidence. No network calls.</footer></main>
<script>
const controls=[document.getElementById('lang'),document.getElementById('kind'),document.getElementById('outcome')];
const rows=Array.from(document.querySelectorAll('tbody tr'));
function filter(){const [lang,kind,outcome]=controls.map(x=>x.value);let visible=0;
for(const row of rows){const d=row.dataset;row.hidden=!!((lang&&lang!==d.language)||(kind&&kind!==d.kind)||(outcome&&outcome!==d.outcome));if(!row.hidden)visible++;}
document.getElementById('visible').textContent=visible+' of '+rows.length+' queries';}
controls.forEach(x=>x.addEventListener('change',filter));filter();
</script></html>"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("report",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        page=render(json.loads(a.report.read_text(encoding="utf-8")))
        with a.output.open("x",encoding="utf-8") as f:f.write(page)
    except (OSError,ValueError,AttributeError) as e:p.exit(2,f"{e}\n")


if __name__=="__main__":main()
