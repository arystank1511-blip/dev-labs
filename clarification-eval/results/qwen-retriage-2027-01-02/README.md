# Actual local Qwen re-triage run (2027-01-02)

Sixteen fictional cases, four RU/KK families with one-resolved and
all-resolved variants. Fixture frozen before inference, SHA256
`638a4650e27c258e616c994db434900c84edc92b48f4b2fed4706c34f42081b9`.
Both formats use unchanged original local_probe policy. Input order,
decoding and schema are identical. Structured representation uses the
actual re-triage pack and explicit English slot keys; plain uses
natural-language localized answer phrases. This is a comparison of
practical input representations, not an isolated punctuation change.

Model: [Qwen2.5-0.5B-Instruct-GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)
Q4_K_M SHA256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`.
Runtime: [llama.cpp b6500](https://github.com/ggml-org/llama.cpp/releases/tag/b6500),
a7a98e0f Linux x64 ZIP SHA256
`716803084e565fe779bc2d01ea576c418be141f8fabac97509bc6d7c3cd786b2`.
CPU, 4 threads, single slot, 2048 context, temperature 0, seed 42,
128-token output cap. Actual raw responses and traces are retained.

| Metric | Plain | Structured |
| --- | ---: | ---: |
| valid responses | 16/16 | 16/16 |
| exact remaining slot sets | 3/16 | 7/16 |
| all-resolved exact | 3/8 | 7/8 |
| one-resolved exact | 0/8 | 0/8 |
| missed remaining blockers | 2/8 | 7/8 |
| reasked answered slots | 13/24 | 3/24 |
| unrelated requested slots | 25 | 0 |
| both-stage exact contrasts | 0/8 | 0/8 |
| RU exact | 0/8 | 3/8 |
| KK exact | 3/8 | 4/8 |

Both completed all requests with stop finish reasons. The structured
representation reduced repeat and unrelated requests on this set,
but missed far more remaining blockers. Its higher overall exact count
comes entirely from the all-resolved stage. Neither format got both
stage variants exact in a single language/family contrast. These
observations do not establish a general language/model or prompt
quality ranking, and no real user or reviewer rating is recorded.
In particular, do not trust a new empty prediction without checking
whether the first review missed a blocking constraint.

Replay from the lab directory without a server:

    d=results/qwen-retriage-2027-01-02
    python retriage_replay.py fixtures/retriage-contrast.jsonl "$d/plain" "$d/structured" replay-fresh

The command audits both raw captures, produces the complete paired
diagnostic report, and builds a local ungraded second-review form.
Saved review-queue rows contain actual model suggestions and fictional
request/answer context, not accepted decisions. No model weights,
private material or fabricated scores are included.
