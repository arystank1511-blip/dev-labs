"""Render the exact packed brief and explicit response values readably in local forms."""
from html import escape

from local_probe import VOCAB
from strict_json import loads
from triage_plan import QUESTIONS

LABELS={
    "ru":("Исходный запрос","Уже полученные ответы","Значение","Выбор делегирован","Разрешённое поле"),
    "kk":("Бастапқы сұрау","Алынған жауаптар","Мән","Таңдау берілді","Рұқсат етілген өріс"),
}


def render_brief(brief,lang):
    fallback=f"<pre>{escape(brief)}</pre>"
    try:
        data=loads(brief)
    except (ValueError,TypeError):
        return fallback
    if (not isinstance(data,dict) or set(data)!={"original_request","explicit_user_responses"}
            or not isinstance(data["original_request"],str) or not data["original_request"].strip()
            or not isinstance(data["explicit_user_responses"],dict)):
        return fallback
    res=data["explicit_user_responses"]
    for slot,answer in res.items():
        if slot not in VOCAB or not isinstance(answer,dict):
            return fallback
        kind=answer.get("kind")
        if kind=="delegated" and set(answer)=={"kind"}:
            continue
        if (kind in ("value","placeholder") and set(answer)=={"kind","value"}
                and isinstance(answer["value"],str) and answer["value"].strip()):
            continue
        return fallback
    labels=LABELS[lang]
    parts=[f"<h3>{labels[0]}</h3><pre>{escape(data['original_request'])}</pre><h3>{labels[1]}</h3>"]
    if res:
        parts.append("<dl>")
        for slot in VOCAB:
            if slot not in res:
                continue
            answer=res[slot]
            kind=answer["kind"]
            parts.append(f"<dt>{escape(QUESTIONS[lang][slot])}</dt><dd>"
                         f"{labels[2] if kind=='value' else labels[3] if kind=='delegated' else labels[4]}")
            if "value" in answer:
                parts.append(f"<pre>{escape(answer['value'])}</pre>")
            parts.append("</dd>")
        parts.append("</dl>")
    else:
        parts.append("<p>—</p>")
    # Keep the exact serialized message accessible; display parsing does not
    # change fingerprints or the submitted review/answer data.
    parts.append(f"<details><summary>Raw message / Нақты мәтін</summary>{fallback}</details>")
    return "".join(parts)
