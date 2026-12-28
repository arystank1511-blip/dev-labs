"""Render a portable, offline blind-review form; no scores are preselected."""
import argparse
from html import escape
from pathlib import Path

from prompt_check import read_rows
from score_review import CRITERIA

RUBRIC = {
    "intent": "Requests the intended artifact and topic",
    "actionability": "Gives the next AI an actionable instruction",
    "retention": "Preserves all supplied constraints without inventions",
}

STYLE = """
body{font:16px system-ui;background:#f5f7fc;color:#1b2440;margin:24px auto;padding:0 16px;max-width:1120px}
article,header{padding:20px;border:1px solid #d4dceb;border-radius:12px;background:white;margin:16px 0}
.outputs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;background:#f6f7fa;padding:12px;border-radius:6px}
fieldset{border:1px solid #d4dceb;border-radius:6px;margin:8px 0;padding:8px}
label{display:inline-block;margin-right:16px;padding:8px}
button{background:#284f9c;color:white;border:0;padding:12px 18px;border-radius:8px;cursor:pointer}
button:focus-visible,input:focus-visible{outline:3px solid #e58422}
@media(max-width:700px){.outputs{grid-template-columns:1fr}}
"""
SCRIPT = """
const form=document.querySelector('form');
form.addEventListener('submit',event=>{
  event.preventDefault();
  if(!form.reportValidity()) return;
  const rows=[];
  for(const card of form.querySelectorAll('article')){
    const row={id:card.dataset.id,A:{},B:{}};
    for(const field of card.querySelectorAll('fieldset')){
      const selected=field.querySelector('input:checked');
      if(!selected){return;}
      row[field.dataset.label][field.dataset.criterion]=Number(selected.value);
    }
    rows.push(JSON.stringify(row));
  }
  const link=document.createElement('a');
  const url=URL.createObjectURL(new Blob([rows.join('\\n')+'\\n'],{type:'application/x-ndjson'}));
  link.href=url;link.download='scores.jsonl';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
"""


def render(rows):
    if not rows:
        raise ValueError("empty review sheet")
    parts = ["<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">",
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             "<title>Blind prompt review</title><style>", STYLE, "</style><body><header>",
             "<h1>Blind prompt review</h1><p>Score each output independently. "
             "Do not guess policy identity. Both may pass or fail. "
             "Evaluate meaning, not just literal overlap. 1 = passes; 0 = fails. "
             "No scores are filled automatically. Export only after all decisions are fixed.</p></header><form>"]
    for index, (key, row) in enumerate(rows.items(), 1):
        if set(row) != {"id", "brief", "A", "B"} or key != row["id"] or any(
                not isinstance(row[field], str) or not row[field].strip() for field in ("id", "brief", "A", "B")):
            raise ValueError(f"{key}: only id, brief, A and B are allowed")
        parts.append(f'<article data-id="{escape(key, quote=True)}"><h2>Case {index}</h2>'
                     f'<h3>Brief</h3><pre>{escape(row["brief"])}</pre><div class="outputs">')
        for label in ("A", "B"):
            parts.append(f'<section><h3>Output {label}</h3><pre>{escape(row[label])}</pre>')
            for criterion in CRITERIA:
                name = f"{index}-{label}-{criterion}"
                parts.append(f'<fieldset data-label="{label}" data-criterion="{criterion}">'
                             f'<legend>{RUBRIC[criterion]}</legend>'
                             f'<label><input type="radio" name="{name}" value="1" required>Pass</label>'
                             f'<label><input type="radio" name="{name}" value="0">Fail</label></fieldset>')
            parts.append("</section>")
        parts.append("</div></article>")
    parts.append('<button type="submit">Export scores.jsonl</button></form><script>'+SCRIPT+'</script></body></html>')
    return "".join(parts)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sheet")
    p.add_argument("output", type=Path)
    args = p.parse_args()
    try:
        html = render(read_rows(args.sheet))
        with args.output.open("x", encoding="utf-8") as out:
            out.write(html)
    except (OSError, ValueError) as exc:
        p.exit(2, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
