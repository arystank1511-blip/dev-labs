"""Capture final prompts from a local model, without sending scoring labels."""
import argparse
import json
from strict_json import loads
from pathlib import Path

from local_probe import load_prompts, request, record_completion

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

# Same task and constraints as the prose example arm, represented as
# actual user/assistant turns; the following target brief remains label-free.
DIALOGUE_EXAMPLES = (
    ("Мне нужен промпт, чтобы ИИ написал план встречи. Сохрани [место].",
     "Напиши план встречи. Сохрани [место]."),
    ("Жиналыс жоспарын жазатын ИИ-ға промпт керек. [орын] белгісін сақта.",
     "Жиналыс жоспарын жаз. [орын] белгісін сақта."),
)
POLICIES = ("basic", "retain", "direct", "example", "dialogue")


def payload(brief, policy, max_tokens=256):
    if type(max_tokens) is not int or not 1<=max_tokens<=1024:
        raise ValueError("max_tokens must be 1..1024")
    if policy not in POLICIES:
        raise ValueError(f"unknown policy: {policy}")
    system = SYSTEM + (RETENTION if policy != "basic" else "")
    if policy in ("direct", "example", "dialogue"):
        system += DIRECT
    if policy == "example":
        system += EXAMPLES
    messages = [{"role": "system", "content": system}]
    if policy == "dialogue":
        for example_input, example_output in DIALOGUE_EXAMPLES:
            messages.extend([
                {"role": "user", "content": example_input},
                {"role": "assistant", "content": json.dumps({"prompt": example_output}, ensure_ascii=False)},
            ])
    messages.append({"role": "user", "content": brief})
    return {
        "messages": messages,
        "temperature": 0,
        "seed": 42,
        "max_tokens": max_tokens,
        "response_format": {"type": "json_object", "schema": {
            "type": "object", "properties": {"prompt": {"type": "string"}},
            "required": ["prompt"], "additionalProperties": False,
        }},
    }


def parse(raw):
    result = loads(raw)
    if not isinstance(result, dict) or set(result) != {"prompt"}:
        raise ValueError("expected exactly one prompt key")
    prompt = result["prompt"]
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("expected a nonempty prompt")
    return prompt


def run(prompts, output, port, policy, call=request, max_tokens=256):
    output.mkdir()
    failures = 0
    with (output / "outputs.jsonl").open("w", encoding="utf-8") as rows, (
        output / "trace.jsonl"
    ).open("w", encoding="utf-8") as trace:
        for key, brief in prompts:
            record = {"id": key}
            try:
                raw = record_completion(call(port, payload(brief, policy, max_tokens)), record)
                value = parse(raw)
            except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
                record["error"] = str(error)
                failures += 1
            else:
                print(json.dumps({"id": key, "prompt": value}, ensure_ascii=False), file=rows, flush=True)
            print(json.dumps(record, ensure_ascii=False), file=trace, flush=True)
    print(f"{policy}: {len(prompts) - failures}/{len(prompts)} valid responses")
    return 2 if failures else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("briefs", type=Path, help="JSONL with only id and brief")
    parser.add_argument("output", type=Path, help="New folder for captures and traces")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--policy", required=True, choices=POLICIES)
    parser.add_argument("--max-tokens",type=int,default=256,help="Generation cap; hold equal across arms")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port out of range")
    try:
        return run(load_prompts(args.briefs), args.output, args.port, args.policy,max_tokens=args.max_tokens)
    except (ValueError, OSError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
