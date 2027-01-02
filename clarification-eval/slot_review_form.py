"""Create a portable editable human-review queue with JSONL import/export."""
import argparse
from html import escape
import json
from pathlib import Path

from local_probe import VOCAB
from slot_review import fingerprint
from prompt_check import read_rows
from retriage_view import render_brief
from triage_plan import QUESTIONS

STYLE = """
body{font:16px system-ui;background:#f5f7fc;color:#1b2440;margin:20px auto;padding:0 16px;max-width:1120px}
header,article{background:white;border:1px solid #d4dceb;border-radius:12px;padding:20px;margin:12px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:#eef3fa;padding:12px;border-radius:6px}
fieldset{border:1px solid #d4dceb;border-radius:6px;display:grid;gap:7px}
textarea{display:block;width:100%;box-sizing:border-box;min-height:70px}
label,button{margin:8px 0}button{background:#284f9c;color:white;border:0;padding:12px 18px;border-radius:8px;cursor:pointer}
.notice{padding:9px;background:#fff3da;border-radius:6px}
"""
SCRIPT = """
const cards=[...document.querySelectorAll('article')];
const status=document.querySelector('#status');
const allowed=cards.length?[...cards[0].querySelectorAll('fieldset input')].map(x=>x.value):[];
function proposed(card){return JSON.parse(card.dataset.proposed);}
function selection(card){return [...card.querySelectorAll('fieldset input:checked')].map(x=>x.value);}
function decision(card){
 const selected=selection(card), reason=card.querySelector('textarea').value;
 const previous=proposed(card);
 if(JSON.stringify(previous)!==JSON.stringify(selected)&&!reason.trim()) throw Error(card.dataset.id+': explain edited or missing proposal.');
 return {id:card.dataset.id,fingerprint:card.dataset.fingerprint,selected,reason};
}
document.querySelector('#export').addEventListener('click',()=>{
 try{
  const reviewed=cards.filter(c=>c.querySelector('.confirmed').checked).map(decision);
  if(!reviewed.length) throw Error('Select at least one reviewed case.');
  const blob=new Blob([reviewed.map(x=>JSON.stringify(x)).join('\\n')+'\\n'],{type:'application/x-ndjson'});
  const url=URL.createObjectURL(blob), link=document.createElement('a');
  link.href=url;link.download='decisions.jsonl';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  status.textContent=reviewed.length+' exported; '+(cards.length-reviewed.length)+' pending.';
 }catch(e){status.textContent=e.message;}
});
document.querySelector('#import').addEventListener('change',async e=>{
 try{
  const file=e.target.files[0];if(!file)return;
  const rows=(await file.text()).split(/\\r?\\n/).filter(x=>x.trim()).map(x=>JSON.parse(x));
  const seen=new Set(), decoded=[];
  for(const row of rows){
   const card=cards.find(c=>c.dataset.id===row.id);
   if(!card||seen.has(row.id)||row.fingerprint!==card.dataset.fingerprint
       ||Object.keys(row).sort().join(',')!=='fingerprint,id,reason,selected'
       ||!Array.isArray(row.selected)||new Set(row.selected).size!==row.selected.length
       ||row.selected.some(x=>!allowed.includes(x))||typeof row.reason!=='string'){
    throw Error('Unknown, duplicate, malformed, or stale decision.');
   }
   const selected=allowed.filter(x=>row.selected.includes(x));
   if(JSON.stringify(proposed(card))!==JSON.stringify(selected)&&!row.reason.trim())throw Error('Edited decision needs a reason.');
   seen.add(row.id); decoded.push([card,selected,row.reason]);
  }
  // Validate entire import before updating any card; other cards stay intact.
  for(const [card, selected, reason] of decoded){
   card.querySelectorAll('fieldset input').forEach(x=>x.checked=selected.includes(x.value));
   card.querySelector('textarea').value=reason;
   card.querySelector('.confirmed').checked=true;
  }
  status.textContent=decoded.length+' saved decisions restored; verify before exporting.';
 }catch(err){status.textContent=err.message;}
 e.target.value='';
});
"""


def render(rows):
    if not rows:
        raise ValueError("empty review queue")
    parts=["<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
           "<title>Clarification review queue</title><style>",STYLE,"</style><body><header><h1>Clarification review queue</h1>",
           "<p>Inspect every brief. Check only the slots that actually block it. Missing prediction is not a no-question recommendation. "
           "Enter a reason when changing the proposal; mark the case reviewed explicitly. Partial export is allowed.</p>",
           '<label>Restore decisions JSONL <input id="import" type="file" accept=".jsonl,application/x-ndjson"></label><p id="status" role="status"></p></header>']
    for key,row in rows.items():
        if set(row)!={"id","brief","language","proposed","fingerprint"} or row["id"]!=key:
            raise ValueError(f"{key}: malformed queue row")
        lang,brief,proposed=row["language"],row["brief"],row["proposed"]
        if (lang not in QUESTIONS or not isinstance(brief,str) or not brief.strip() or
                (proposed is not None and (not isinstance(proposed,list) or
                proposed!=[slot for slot in VOCAB if slot in proposed])) or
                row["fingerprint"]!=fingerprint(key,brief,lang,proposed)):
            raise ValueError(f"{key}: invalid queue input or fingerprint")
        esc=lambda s:escape(s,quote=True)
        parts.append(f'<article data-id="{esc(key)}" data-fingerprint="{esc(row["fingerprint"])}" '
                     f'data-proposed="{esc(json.dumps(proposed,separators=(",",":")))}"><h2>{esc(key)} ({lang})</h2>'
                     f'{render_brief(brief,lang)}<p class="notice">Model proposal: '
                     f'{escape("unavailable" if proposed is None else ", ".join(proposed) or "no questions")}</p><fieldset><legend>Required slots</legend>')
        for slot in VOCAB:
            checked=" checked" if proposed is not None and slot in proposed else ""
            parts.append(f'<label><input type="checkbox" value="{slot}"{checked}> {escape(QUESTIONS[lang][slot])}</label>')
        parts.append('</fieldset><label>Reason for changes <textarea></textarea></label>'
                     '<label><input class="confirmed" type="checkbox"> I reviewed this case</label></article>')
    parts.append('<button id="export">Export reviewed decisions</button><script>'+SCRIPT+'</script></body></html>')
    return "".join(parts)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("queue")
    p.add_argument("output",type=Path)
    args=p.parse_args()
    try:
        html=render(read_rows(args.queue))
        with args.output.open("x",encoding="utf-8") as out:
            out.write(html)
    except (OSError,ValueError,TypeError) as exc:
        p.exit(2,f"{exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
