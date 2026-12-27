# Local multilingual E5 capture: exam-cycle date scope

Actual CPU ONNX inference on the five paraphrases and six queries in
`fixtures/date-scope`. Model and tokenizer SHA-256 are in the manifest.
Use the existing `E5-LOCAL.md` setup and these commands from repo root:
```sh
f=ml-toolkit/fixtures/date-scope
python ml-toolkit/e5_local_encoder.py "$f/corpus.jsonl" --role passage --model "$MODEL" --tokenizer "$TOKENIZER" > /tmp/date-doc.jsonl
python ml-toolkit/e5_local_encoder.py "$f/queries.jsonl" --role query --model "$MODEL" --tokenizer "$TOKENIZER" > /tmp/date-query.jsonl
python ml-toolkit/vector_search.py /tmp/date-doc.jsonl /tmp/date-query.jsonl --k 3
```
E5 ranked all four same-language/same-cycle notices first, as did word BM25.
Char3 ranked two wrong-cycle notices first. The correct notice was in all
four top-three result lists for every method. Both year-unspecified E5 queries
ranked the newer notice first. Without a requested year that is **not**
evidence of user intent. These are selected tiny cases, not a general ranking
quality claim. No model binaries or embeddings are stored here.
