"""Capture comparable clarification predictions from a loopback llama.cpp server."""
import argparse
from dataclasses import dataclass
import json
from strict_json import loads
from pathlib import Path
import urllib.request

VOCAB = ("duration", "budget", "city", "source", "language", "recipient", "format", "other")
BASE_POLICY = (
    'You triage requests in Russian or Kazakh. What info must be clarified before following all '
    'explicit requirements? Ask only when required input is missing or requirements conflict. '
    'If a detail is provided or delegated to you, do not ask. Do not answer the task. '
    'Return a JSON object {"slots": [...]} with a unique list of zero or more labels: '
    'duration (runtime), budget (price limits), city (city name), source (missing input file), '
    'language (output language), recipient (person receiving a message), format (output structure), '
    'other (other required info). Return {"slots": []} when no clarification is required.'
)
DECISION_RULE = (
    ' Before selecting a slot, check whether you can complete the task as written. '
    'If the user provided the value, left the choice to you, or explicitly allowed a placeholder, '
    'do not select that slot. If a non-negotiable value is missing, a required source is absent, '
    'or two hard constraints conflict, select only that blocking slot. '
    'Never list categories merely because they exist in the allowed vocabulary.'
)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def load_prompts(path):
    seen = set()
    prompts = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = loads(line)
        if not isinstance(row, dict) or set(row) != {"id", "brief"}:
            raise ValueError("expected a label-free id/brief row from prepare.py")
        key, brief = row["id"], row["brief"]
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("expected a unique nonempty id")
        if not isinstance(brief, str) or not brief.strip():
            raise ValueError(f"case {key!r} requires a brief")
        seen.add(key)
        prompts.append((key, brief))
    if not prompts:
        raise ValueError("no prompts")
    return prompts


def payload(brief, policy):
    system = BASE_POLICY + (DECISION_RULE if policy == "blockers-only" else "")
    return {
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": brief}],
        "temperature": 0, "seed": 42, "max_tokens": 128,
        "response_format": {"type": "json_object", "schema": {
            "type": "object", "properties": {"slots": {
                "type": "array", "maxItems": 8, "items": {"type": "string", "enum": VOCAB},
            }}, "required": ["slots"], "additionalProperties": False,
        }},
    }


def parse(raw):
    row = loads(raw)
    if not isinstance(row, dict) or set(row) != {"slots"}:
        raise ValueError("expected a single slots key")
    slots = row["slots"]
    if not isinstance(slots, list) or len(slots) > 8 or any(s not in VOCAB for s in slots):
        raise ValueError("invalid slot list")
    return list(dict.fromkeys(slots))


@dataclass(frozen=True)
class Completion:
    content: object
    finish_reason: str | None = None
    usage: dict | None = None


def extract_completion(body):
    choice = body["choices"][0]
    reason = choice.get("finish_reason")
    counts = body.get("usage")
    usage = None
    if isinstance(counts, dict):
        usage = {key: counts[key] for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                 if type(counts.get(key)) is int and counts[key]>=0}
    return Completion(choice["message"].get("content"),
                      reason if isinstance(reason,str) else None,usage)


def record_completion(value, record):
    # Bare strings remain a supported adapter for offline test doubles.
    item = value if isinstance(value,Completion) else Completion(value)
    record.update(response=item.content,finish_reason=item.finish_reason,usage=item.usage)
    return item.content


def request(port, data):
    url = f"http://127.0.0.1:{port}/v1/chat/completions"
    req = urllib.request.Request(url, json.dumps(data, ensure_ascii=False).encode(),
                                 {"Content-Type": "application/json"})
    with OPENER.open(req, timeout=60) as response:
        return extract_completion(json.load(response))


def run(prompts, out, port, policy, call=request):
    out.mkdir()
    failures = 0
    with (out / "predictions.jsonl").open("w", encoding="utf-8") as predictions, (
        out / "trace.jsonl"
    ).open("w", encoding="utf-8") as trace:
        for key, brief in prompts:
            record = {"id": key}
            try:
                raw = record_completion(call(port, payload(brief, policy)), record)
                slots = parse(raw)
                print(json.dumps({"id": key, "predicted": slots}), file=predictions, flush=True)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
                failures += 1
                record["error"] = str(exc)
            print(json.dumps(record, ensure_ascii=False), file=trace, flush=True)
    print(f"{policy}: {len(prompts) - failures}/{len(prompts)} valid; {failures} failed")
    return 2 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompts", type=Path)
    parser.add_argument("output", type=Path, help="New folder for predictions and raw traces.")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--policy", choices=("original", "blockers-only"), required=True)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port out of range")
    try:
        return run(load_prompts(args.prompts), args.output, args.port, args.policy)
    except (ValueError, OSError) as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
