"""Export label-free prompts and a deterministic no-clarification baseline."""
import argparse
import json
from strict_json import loads
from pathlib import Path

from eval import language_breakdown, load, score

DEFAULT_GOLD = Path(__file__).resolve().parent / "fixtures" / "paired-ru-kk.jsonl"


def write_jsonl(path, rows):
    with path.open("x", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


def prepare(gold, out):
    languages = {}
    expected = load(gold, "expected", languages)
    prompts = []
    for line in gold.read_text(encoding="utf-8").splitlines():
        if line.strip():
            row = loads(line)
            brief = row.get("brief")
            if not isinstance(brief, str) or not brief.strip():
                raise ValueError(f"case {row['id']!r} requires a nonempty brief")
            prompts.append({"id": row["id"], "brief": brief})
    baseline = dict.fromkeys(expected, set())
    report = score(expected, baseline)
    report["by_language"] = language_breakdown(expected, baseline, languages)
    out.mkdir()
    write_jsonl(out / "prompts.jsonl", prompts)
    write_jsonl(out / "never-ask.jsonl", ({"id": k, "predicted": []} for k in baseline))
    (out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New output directory; refuses to overwrite.")
    parser.add_argument("--gold", type=Path, default=DEFAULT_GOLD)
    args = parser.parse_args()
    try:
        report = prepare(args.gold, args.output)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\n")
    print(f"Never-ask baseline: {report['exact']}/{report['cases']} exact, "
          f"{report['fn']} required slots missed. Files written to {args.output}")


if __name__ == "__main__":
    main()
