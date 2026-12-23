"""Capture final prompts from a local model, without sending scoring labels."""
import argparse
import json
from pathlib import Path

from local_probe import load_prompts, request

SYSTEM = (
    "Rewrite the user's brief as a prompt for another AI, in the same language "
    "as the brief. Return a JSON object with one string at key prompt. "
    "Do not perform the task yourself."
)
RETENTION = (
    " Preserve every explicit date and bracketed placeholder exactly as written. "
    "Do not replace a placeholder with an invented value."
)

DIRECT = (
    " If the brief asks for a prompt indirectly, turn it into a direct instruction "
    "to the next AI. If it is already a direct instruction, keep it unless an edit is needed."
)

EXAMPLES = (
    " Example (Russian): input: Мне нужен промпт, чтобы ИИ написал план встречи. "
    "Сохрани [место]. Output prompt: Напиши план встречи. Сохрани [место]. "
    "Example (Kazakh): input: Жиналыс жоспарын жазатын ИИ-ға промпт керек. "
    "[орын] белгісін сақта. Output prompt: Жиналыс жоспарын жаз. [орын] белгісін сақта."
)


def payload(brief, policy):
    return {
        "messages": [
            {"role": "system", "content": SYSTEM + (RETENTION if policy in ("retain", "direct", "example") else "")
                        + (DIRECT if policy in ("direct","example") else "")
                        + (EXAMPLES if policy == "example" else "")},
            {"role": "user", "content": brief},
        ],
        "temperature": 0,
        "seed": 42,
        "max_tokens": 256,
        "response_format": {"type": "json_object", "schema": {
            "type": "object", "properties": {"prompt": {"type": "string"}},
            "required": ["prompt"], "additionalProperties": False,
        }},
    }


def parse(raw):
    result = json.loads(raw)
    if not isinstance(result, dict) or set(result) != {"prompt"}:
        raise ValueError("expected exactly one prompt key")
    prompt = result["prompt"]
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("expected a nonempty prompt")
    return prompt


def run(prompts, output, port, policy, call=request):
    output.mkdir()
    failures = 0
    with (output / "outputs.jsonl").open("w", encoding="utf-8") as rows, (
        output / "trace.jsonl"
    ).open("w", encoding="utf-8") as trace:
        for key, brief in prompts:
            record = {"id": key}
            try:
                raw = call(port, payload(brief, policy))
                record["response"] = raw
                value = parse(raw)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                record["error"] = str(error)
                failures += 1
            else:
                print(json.dumps({"id": key, "prompt": value}, ensure_ascii=False), file=rows)
            print(json.dumps(record, ensure_ascii=False), file=trace)
    print(f"{policy}: {len(prompts) - failures}/{len(prompts)} valid responses")
    return 2 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("briefs", type=Path, help="JSONL with only id and brief")
    parser.add_argument("output", type=Path, help="New folder for captures and traces")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--policy", required=True, choices=("basic", "retain", "direct", "example"))
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port out of range")
    try:
        return run(load_prompts(args.briefs), args.output, args.port, args.policy)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
