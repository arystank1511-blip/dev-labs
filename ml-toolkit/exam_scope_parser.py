"""A narrowly scoped bilingual rule parser for explicit January ENT cycle requests.

Recognizes the exam year only when associated with ENT/ҰБТ in specified
patterns. A bare year or ambiguous cycle is not assumed. This is not a
general date parser or a learned model. Unknown field or domain is rejected.
"""
import argparse
import json
import re
import unicodedata

from bm25_search import read

YEAR = r"(?<!\d)(20\d{2})(?!\d)"
RU = r"январск\w*\s+ент"
KK = r"қаңтар\s+ұбт"
CYCLE_PATTERNS = (
    RU + r"\s+" + YEAR,
    YEAR + r"\s+(?:года\s+)?" + RU,
    YEAR + r"\s+жылғы\s+" + KK,
    KK + r"\w*[-\s]*" + YEAR,
)
FIELDS = {
    "open_date": (r"открылась", r"открывается", r"начал[а-я]+", r"ашыл\w*", r"бастал\w*"),
    "close_time": (r"во сколько", r"до скольки", r"сағат нешеде", r"сағат нешеге"),
    "close_date": (r"до какого", r"заканч\w*", r"қай күнге", r"қашан аяқтал\w*"),
    "payment_duration": (r"сколько времени.*оплат", r"в течение.*оплат", r"төлем\w*.*қанша уақыт", r"қанша уақыт.*төле"),
}


def parse(text):
    if not isinstance(text,str) or not text.strip():
        raise ValueError("nonempty question required")
    text=unicodedata.normalize("NFKC",text).casefold()
    if not (re.search(RU,text) or re.search(KK,text)):
        return dict(status="unsupported_domain", cycle=None, field=None)
    found={int(year) for pattern in CYCLE_PATTERNS for year in re.findall(pattern,text)}
    fields={field for field,patterns in FIELDS.items() if any(re.search(p,text) for p in patterns)}
    if len(fields)!=1:
        return dict(status="unsupported_field",cycle=None,field=None)
    field=next(iter(fields))
    if field=="payment_duration":
        return dict(status="general_payment",cycle=None,field=field,general=True)
    if len(found)!=1:
        return dict(status="clarify_cycle",cycle=None,field=field,general=False)
    return dict(status="parsed",cycle=next(iter(found)),field=field,general=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("queries")
    a=p.parse_args()
    try:
        rows=[dict(id=r["id"],**parse(r["text"])) for r in read(a.queries)]
    except (OSError,ValueError,KeyError,TypeError) as exc:p.exit(2,f"{exc}\n")
    for row in rows:print(json.dumps(row,ensure_ascii=False))


if __name__=="__main__":main()
