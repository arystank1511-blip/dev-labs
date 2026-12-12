# Clarification Eval

A small offline CLI to compare a prompt assistant's clarifying questions against labeled examples. It evaluates which information slots were asked about, not writing quality.

## Run

Python 3.10+, no third-party dependencies.

    python eval.py expected.jsonl predicted.jsonl
    python -m unittest -v

Compare two prediction files on exactly the same cases:

    python eval.py expected.jsonl predicted.jsonl --baseline baseline.jsonl

The comparison returns both scores and candidate-minus-baseline deltas. A positive delta in missed or unnecessary slots (`fn` or `fp`) is worse. Per-case transitions list fixes, regressions, and changes that leave a case wrong. The synthetic comparison keeps exact match at 1/2 but fixes the Russian example and regresses on the Kazakh one.

The included examples are fictional and the predictions are handwritten. The sample should give one exact case out of two and one unneeded question. This is a demonstration, not a model benchmark.

## Architecture

JSONL gold labels and predictions → validation and exact case-ID matching → per-slot precision/recall, per-case exact match and an error list. Undefined ratios are JSON null. Exit 2 means invalid input, not a poor score.

For a real comparison, run both candidates on the same held-out prompts, map each question to a slot with one fixed labeling guide, and supply separate prediction files. Report results by language once there are enough cases. Never use private project data as a fixture.

## Language breakdown

Add `--by-language` to a single run or a baseline comparison. Each gold row needs a nonempty `language` tag (for example `ru` or `kk`); predictions are matched by case ID and need no tag. The output keeps the overall scores and adds a `by_language` result with case counts. Missing language metadata is an input error only when the breakdown is requested.

    python eval.py expected.jsonl predicted.jsonl --baseline baseline.jsonl --by-language

In the included two-case synthetic fixture, exact matches change by +1 for Russian and -1 for Kazakh, cancelling out overall. With one case per language this only demonstrates reporting, not relative model quality.
