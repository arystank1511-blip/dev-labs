# Date scope: January ENT / ҰБТ
Five short original paraphrases of official public announcements, retrieved 2026-12-26.
The Ministry notices were published on 2025-12-18 (2026 exam) and 2026-12-18 (2027 exam).
The NTC payment instruction is a separate duration, not a registration deadline.
Each record links to the original public source. The cycle and expected fields on the
queries are human annotations, not predictions. For a query without a cycle the
expected behavior is to clarify the year, not assume the most recent document.
The 2026 notice does not specify the closing time. Do not impute 18:00.
Keep all six queries and the five passages in a single source family when splitting
experiments. These paraphrases are not authoritative live registration advice.

Baseline (actual offline CLI on these five paraphrases, k=3):
word BM25 top-1 same-cycle/same-language 4/4; char3 2/4; both 4/4 at k=3.
For both explicit 2026 queries char3 puts the 2027 notice first.
The two bare questions have no specified target year and are not counted in
retrieval-hit denominators. These are tiny selected regression cases, not a
general comparison of BM25 variants.

```sh
python ml-toolkit/bm25_search.py ml-toolkit/fixtures/date-scope/corpus.jsonl ml-toolkit/fixtures/date-scope/queries.jsonl --mode char3 --k 3
```
