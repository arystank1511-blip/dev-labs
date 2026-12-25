# Bilingual lexical retrieval comparison

Run from this folder:

    python lexical_comparison.py fixtures/lexical/corpus.jsonl fixtures/lexical-extended/queries.jsonl fixtures/lexical-extended/gold.jsonl --k 3 > comparison.json

Four existing fictional documents, four original queries, two morphological
variants, two explicitly unsupported price questions. Relevance labels are
separate from retrieval. The eight fixed controls are not a held-out domain
test and do not provide an estimate of semantic quality.

| Metric | Word BM25 | Within-word char3 BM25 |
| --- | ---: | ---: |
| Answerable hit@1 | 3/6 | 5/6 |
| Answerable hit@3 | 3/6 | 6/6 |
| Paraphrase hit@1 | 0/2 | 1/2 |
| Paraphrase hit@3 | 0/2 | 2/2 |
| Morphology hit@1 | 1/2 | 2/2 |
| Supported groups with every variant hitting @3 | 0/2 | 2/2 |
| Unsupported questions with positive candidates | 1/2 | 2/2 |

Character overlap recovers inflections on this fixture but brings unrelated
matches too. For the Russian paraphrase, the library document ranks first.
Both unsupported price queries produce candidates in char3 mode; relevant
location documents contain no price evidence. Scores are not calibrated
probabilities, and retrieval success does not prove answer correctness.
Before selecting a production method, freeze a broader held-out set with
more domains, languages and no-answer controls and inspect the ranked evidence.
