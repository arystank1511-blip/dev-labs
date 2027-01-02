"""Render a local, portable answer form for the reviewed question queue."""
import argparse
from html import escape
from pathlib import Path
import re

from prompt_check import read_rows
from retriage_view import render_brief
from triage_plan import QUESTIONS

STYLE="""
body{font:16px system-ui;background:#f4f7fc;color:#1c2841;max-width:900px;margin:20px auto;padding:0 16px}
header,article{background:white;border:1px solid #cdd7e8;border-radius:12px;padding:20px;margin:12px 0}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:#eef3fa;padding:12px}
fieldset{margin:8px 0;border:1px solid #ccd5e5;border-radius:8px}
select,textarea{display:block;width:100%;padding:8px;box-sizing:border-box;margin:8px 0}
button{background:#224c92;color:white;padding:12px 16px;border:0;border-radius:8px}
"""
SCRIPT="""
const status=document.querySelector('#status');
document.querySelector('#export').addEventListener('click',()=>{
 try {
  const rows=[];
  for(const card of document.querySelectorAll('article')){
   const answers={};
   for(const field of card.querySelectorAll('fieldset')){
    const kind=field.querySelector('select').value, value=field.querySelector('textarea').value;
    if(!kind){if(value.trim())throw Error('Select response kind for '+field.dataset.slot);continue;}
    if(kind==='delegated'){
     if(value.trim())throw Error('Delegation must not contain an unused value.');
     answers[field.dataset.slot]={kind};
    }else{
     if(!value.trim())throw Error('Enter a value for '+field.dataset.slot);
     answers[field.dataset.slot]={kind,value};
    }
   }
   if(Object.keys(answers).length)rows.push({id:card.dataset.id,fingerprint:card.dataset.fingerprint,answers});
  }
  if(!rows.length)throw Error('No explicit answers to export.');
  const url=URL.createObjectURL(new Blob([rows.map(x=>JSON.stringify(x)).join('\\n')+'\\n'],{type:'application/x-ndjson'}));
  const link=document.createElement('a');link.href=url;link.download='answers.jsonl';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);status.textContent=rows.length+' case(s) exported.';
 }catch(e){status.textContent=e.message;}
});
"""
LABELS={
    "ru":("Выбери тип ответа","Не отвечено","Указать значение","Оставить выбор помощнику","Разрешить шаблонное поле","Значение / поле"),
    "kk":("Жауап түрін таңда","Жауап берілмеді","Мәнін көрсет","Таңдауды көмекшіге қалдыр","Үлгілік өріске рұқсат бер","Мән / өріс"),
}


def render(rows):
    if not rows:
        raise ValueError("no reviewed questions to answer")
    parts=["<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">",
           "<title>Clarification answers</title><style>",STYLE,"</style><body><header><h1>Clarification answers</h1>",
           "<p>Ответь только на нужные вопросы. / Тек қажет сұрақтарға жауап бер. "
           "Unanswered slots remain pending. Delegation and placeholders are explicit choices.</p></header>"]
    for key,row in rows.items():
        if set(row)!={"id","brief","language","questions","fingerprint"} or row["id"]!=key:
            raise ValueError(f"{key}: invalid answer queue metadata")
        lang,brief,questions,fp=(row[k] for k in ("language","brief","questions","fingerprint"))
        if (lang not in LABELS or not isinstance(brief,str) or not brief.strip() or
                not isinstance(fp,str) or not re.fullmatch(r"[0-9a-f]{64}",fp) or
                not isinstance(questions,list) or not questions):
            raise ValueError(f"{key}: invalid answer queue")
        parts.append(f'<article data-id="{escape(key,quote=True)}" data-fingerprint="{fp}"><h2>{escape(key)}</h2>{render_brief(brief,lang)}')
        seen=set()
        labels=LABELS[lang]
        for question in questions:
            if not isinstance(question,dict) or set(question)!={"slot","text"}:
                raise ValueError(f"{key}: invalid question")
            slot=question["slot"]
            if slot not in QUESTIONS[lang] or slot in seen or question["text"]!=QUESTIONS[lang][slot]:
                raise ValueError(f"{key}: unexpected question")
            seen.add(slot)
            parts.append(f'<fieldset data-slot="{slot}"><legend>{escape(question["text"])}</legend><label>{labels[0]}'
                         f'<select><option value="">{labels[1]}</option><option value="value">{labels[2]}</option>'
                         f'<option value="delegated">{labels[3]}</option><option value="placeholder">{labels[4]}</option>'
                         f'</select></label><label>{labels[5]}<textarea></textarea></label></fieldset>')
        parts.append("</article>")
    parts.append('<button id="export">Export answers / Жауаптарды жүктеу</button><p id="status" role="status"></p><script>'+SCRIPT+'</script></body></html>')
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
