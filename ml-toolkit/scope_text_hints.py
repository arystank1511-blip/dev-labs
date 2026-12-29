"""Conservative RU/KK/EN token hints, not a language-understanding model.

Recognizes a narrow set of literal mentions; negation, quoted examples and
historical mentions may produce false positives. Preserve multiple hints so
that conflicts result in clarification rather than first-match selection.
"""
import argparse
import json
import re
import unicodedata

PLATFORMS = {
    "desktop": r"(?<!\w)(?:desktop|windows|ноутбук\w*|компьютер\w*|пк)(?!\w)",
    "mobile": r"(?<!\w)(?:mobile|android|iphone|телефон\w*|смартфон\w*)(?!\w)",
}
VERSION = re.compile(r"(?<!\w)(?:v|верси[яиюей]|нұсқа(?:сы|сын)?|version)\s*([1-9]\d*)(?![\w.]|[-]\d)", re.I)


def extract(text):
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    text = unicodedata.normalize("NFC", text).casefold()
    result = [dict(field="platform",source="text",value=key)
              for key,pattern in PLATFORMS.items() if re.search(pattern,text)]
    result += [dict(field="version",source="text",value=n)
               for n in sorted({int(m.group(1)) for m in VERSION.finditer(text)})]
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("text")
    print(json.dumps(extract(parser.parse_args().text),ensure_ascii=False))
