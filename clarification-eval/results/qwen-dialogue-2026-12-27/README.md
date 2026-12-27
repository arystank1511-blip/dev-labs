# Matched local-model replay, 2026-12-27

Model: [Qwen/Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF),
q4_k_m, GGUF SHA-256
`74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
Runtime: [llama.cpp b6500](https://github.com/ggml-org/llama.cpp/releases/tag/b6500),
a7a98e0f, Ubuntu x64 binary ZIP SHA-256
`716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2`.
CPU, 4 threads, single slot, 2048 context, same seed 42, temperature 0
and cap 256 for each arm. The only policy change is message content and,
for dialogue, the two worked examples as actual alternating turns with
JSON assistant messages. All eight public synthetic review briefs were
used in their original order.

| Policy | Valid captures | Literal/date checks | Normalized echoes |
| --- | --- | --- | --- |
| direct | 8/8 | 6/8 | 4/8 |
| example (prose) | 7/8 | not evaluated (incomplete) | not evaluated |
| dialogue (JSON turns) | 8/8 | 8/8 | 3/8 |

The prose arm repeats the prior `k01-indirect` failure:
finish_reason=length, 256 tokens, malformed JSON. Dialogue produced valid
JSON on all eight and maintained the required literals (RU 2/4→4/4, KK
4/4→4/4). The Kazakh indirect brief k01 remained a normalized echo, so the
result does not establish semantic rewriting improvement. No human or
assistant rubric rating was made. Eight synthetic cases and one small
model do not establish a general quality gain.

From the lab directory, replay the saved evidence without a server:

    d=results/qwen-dialogue-2026-12-27
    python capture_comparison.py fixtures/review-contracts.jsonl "$d/direct" "$d/example"  # exit 1
    python capture_comparison.py fixtures/review-contracts.jsonl "$d/direct" "$d/dialogue" # exit 0
    python prompt_check.py fixtures/review-contracts.jsonl "$d/dialogue/outputs.jsonl" --briefs fixtures/review-briefs.jsonl
    python trace_summary.py fixtures/review-briefs.jsonl "$d/example/trace.jsonl"
    python blind_review.py fixtures/review-contracts.jsonl fixtures/review-briefs.jsonl "$d/direct/outputs.jsonl" "$d/dialogue/outputs.jsonl" review-fresh --arms direct dialogue

The last command produces an ungraded packet with a hidden key; the
packet contains all eight paired outputs. Do not include the failed
prose arm in a complete semantic comparison. Raw traces are included,
including its failure. No model weights are stored in this repository.
