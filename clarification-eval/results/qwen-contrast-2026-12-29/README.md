# Permission-sensitive clarification replay (2026-12-29)

Twenty new fictional briefs, five matched RU/KK families, one blocked and
one allowed variant per language. Fixture frozen before inference, SHA256
`96c2b204926b85e7c98a6f4d6b8664f061dd88209105e2d3b55061e679696522`.
The tested original and blockers-only policies were not changed. Only the
brief, not its ID, gold, language or contrast label, was sent to the model.
These are controlled synthetic examples, not a representative private
holdout or a comparison of model families.

Model: [Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
Q4_K_M, SHA256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
Runtime: [llama.cpp b6500](https://github.com/ggml-org/llama.cpp/releases/tag/b6500),
a7a98e0f, Linux x64 ZIP SHA256
`716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2`.
CPU, 4 threads, single slot, 2048 context, temperature 0, seed 42,
128-token output cap, same order and constrained output schema.

| Metric | Original | Blockers-only |
| --- | ---: | ---: |
| valid responses | 20/20 | 20/20 |
| exact slot sets | 6/20 | 4/20 |
| RU exact | 1/10 | 0/10 |
| KK exact | 5/10 | 4/10 |
| true-positive slots | 3 | 3 |
| unnecessary slots | 24 | 29 |
| missed required slots | 7 | 7 |
| both-exact permission contrasts | 0/10 | 0/10 |
| fully exact bilingual families | 0/5 | 0/5 |
| target detected when blocked | 3/10 | 3/10 |
| target asked when allowed | 4/10 | 4/10 |

Both arms completed all requests with stop finish reasons. The extra
decision clause worsened exact matching and unnecessary-slot counts on
this fixture; it did not solve missed required slots. There were no
both-exact contrasts, even though standalone exact matching was nonzero.
Never-ask would get 10/20 exact, but also zero both-exact contrasts;
neither policy is ready for unsupervised clarification. This experiment
does not show why the model made the errors; it is not broad evidence
against decision rules or a semantic quality rating.

Replay from the lab directory without a server:

    d=results/qwen-contrast-2026-12-29
    g=fixtures/clarification-contrast-ru-kk.jsonl
    python slot_capture_audit.py "$d/prompts.jsonl" "$d/original"
    python slot_capture_audit.py "$d/prompts.jsonl" "$d/blockers-only"
    python contrast_eval.py "$g" "$d/original/predictions.jsonl"
    python contrast_eval.py "$g" "$d/blockers-only/predictions.jsonl"
    python eval.py "$g" "$d/blockers-only/predictions.jsonl" --baseline "$d/original/predictions.jsonl" --by-language --by-pair --fail-on-regression

The final command exits 1 due to actual measured regressions in RU/KK,
not tool failure. The raw captures are retained, and the reports include
every case. No model weights or fabricated scores are published.
