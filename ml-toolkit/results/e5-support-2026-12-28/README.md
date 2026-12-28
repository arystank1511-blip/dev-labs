# Local multilingual E5 support capture

Actual CPU ONNX inference on the invented NoteDock knowledge base
and sixteen RU/KK tickets. Model and tokenizer SHA-256 in manifest.
All nine candidate ranks are saved to distinguish truncation from
filtering, not to claim a production index supports metadata filters.

From repo root, using the existing E5-LOCAL.md setup:

```sh
f=ml-toolkit/fixtures/support-triage
python ml-toolkit/e5_local_encoder.py "$f/corpus.jsonl" --role passage --model "$MODEL" --tokenizer "$TOKENIZER" > /tmp/support-doc.jsonl
python ml-toolkit/e5_local_encoder.py "$f/queries.jsonl" --role query --model "$MODEL" --tokenizer "$TOKENIZER" > /tmp/support-query.jsonl
python ml-toolkit/vector_search.py /tmp/support-doc.jsonl /tmp/support-query.jsonl --k 9
```

Raw relevance at k=3 (ten cases with eligible evidence):
word BM25 hit@1 3/10, hit@3 7/10; char3 3/10, 6/10;
E5 8/10, 9/10. For the RU desktop sync ticket E5 put the
retired v1 article first, with v2 third. A candidate's cosine
does not establish scope or current validity.

With manually supplied exact version/platform/family metadata, filtering
the full captured list before truncation gives all three methods 10/10
at rank 1 on this small fixture. This is a deliberately favorable
metadata control (one eligible source per answerable case), not learned
reranking, proof of production filtering, or general quality. No actions
are executed. No real service, documents or user data.
