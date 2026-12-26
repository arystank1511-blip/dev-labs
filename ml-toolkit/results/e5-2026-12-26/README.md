# Local E5 vs lexical retrieval, 2026-12-26

Two small fictional RU/KK control sets. E5 rankings are actual local
intfloat/multilingual-e5-small output (pinned ONNX revision and file hashes
in manifest.json), not generated labels. No external inference API was
called. RRF combines char3 and E5 at k=3 with rank constant 60. The raw
vectors/model weights are not committed. See [local encoder instructions](../../E5-LOCAL.md).

Original eight lexical controls: six answerable, two unsupported.
The answerable Hit@1/Hit@3 counts are 3/6 and 3/6 for word BM25,
5/6 and 6/6 for char3, and 6/6 and 6/6 for E5. Both unsupported
price queries still have candidates with E5 and char3 (word: one of two).
These are the same fixed examples used earlier, not a blind holdout.

New grounding controls (eight fictional queries, ten claim propositions).
Retrieval relevance uses same-language passages; a passage explicitly
denying a proposition can be relevant.

| Method | Hit@1 | Hit@3 | Resolved claims @3 | No-evidence queries with candidates |
| --- | ---: | ---: | ---: | ---: |
| Word | 2/6 | 4/6 | 4/10 | 2/2 |
| Char3 | 6/6 | 6/6 | 8/10 | 2/2 |
| E5 | 6/6 | 6/6 | 8/10 | 2/2 |
| Char3+E5 RRF | 6/6 | 6/6 | 8/10 | 2/2 |

In each of char3, E5 and RRF, both direction pairs retrieve identical
document orders. Char3 and RRF also have identical within-pair scores;
E5 has different scores but the Kazakh reverse positive proposition
actually receives a higher leading cosine (0.8425 vs 0.8375).
It is therefore unsafe to interpret these ranking scores as verification
of direction. Two price claims remain unknown even with a positive
candidate. This is an offline grounding check based on annotations, not
a real answer generator or domain quality estimate.

From ml-toolkit, reproduce the comparison without downloading a model:

    D=fixtures/grounding-ru-kk
    python bm25_search.py "$D/corpus.jsonl" "$D/queries.jsonl" --mode word > word.jsonl
    python bm25_search.py "$D/corpus.jsonl" "$D/queries.jsonl" --mode char3 > char3.jsonl
    python rank_fusion.py char3.jsonl results/e5-2026-12-26/ground-dense.jsonl --k 3 > fused.jsonl
    python compare_grounded_runs.py "$D/corpus.jsonl" "$D/judgments.jsonl" --pairs "$D/pairs.jsonl" --run word word.jsonl --run char3 char3.jsonl --run e5 results/e5-2026-12-26/ground-dense.jsonl --run rrf fused.jsonl > comparison.json

The saved model capture is reproducible with the pinned inputs; numerical
differences across runtime/hardware versions are possible.
