# Local multilingual-E5-small

Optional local inference adapter. The upstream model is
[intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small)
(MIT). Revision `614241f622f53c4eeff9890bdc4f31cfecc418b3` was tested with
its unquantized `onnx/model.onnx` and `onnx/tokenizer.json`.
No external inference calls or model downloads happen in this script.

Tested dependencies: Python 3, onnxruntime 1.20.1, tokenizers 0.21.0, NumPy.
Keep them in an optional virtual environment. Obtain the two files from the
pinned upstream revision and verify hashes before use:

- model.onnx SHA-256: ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665
- tokenizer.json SHA-256: 0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39

    python e5_local_encoder.py docs.jsonl --role passage --model model.onnx --tokenizer tokenizer.json > docs-vectors.jsonl
    python e5_local_encoder.py queries.jsonl --role query --model model.onnx --tokenizer tokenizer.json > query-vectors.jsonl
    python vector_search.py docs-vectors.jsonl query-vectors.jsonl --k 3

Inputs are id,text JSONL. The CLI uses the upstream query/passage prefixes
even on non-English inputs, masked mean pooling, L2 normalization, CPU,
max 512 tokenizer tokens and 384 output dimensions. Long inputs are
truncated to the configured max; chunk source text before encoding if
necessary. This produces cosine retrieval scores, not calibrated confidence.
Unit tests cover adapter input and pooling; the model itself is not fetched
on CI. Inference was exercised on eight fictional bilingual queries locally.
