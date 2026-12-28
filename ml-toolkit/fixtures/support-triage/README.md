# Fictional support ticket triage regression

NoteDock is invented for this lab. Nine small sample knowledge-base passages
and sixteen matched RU/KK tickets cover desktop/mobile, version 1 vs 2,
retired content, ambiguous scope, an unsupported refund request, a change
requiring confirmation, and escalation. No real customer data, credentials,
service URLs or actions. Metadata and desired outcomes are human-designed
labels; no model extracts them.

All translations/paraphrases of a ticket or knowledge source belong in the
same family when building a later train/validation/holdout split. These are
selected controls, not a statistically representative quality test.

Run the existing lexical baseline from repo root:

```sh
python ml-toolkit/bm25_search.py ml-toolkit/fixtures/support-triage/corpus.jsonl ml-toolkit/fixtures/support-triage/queries.jsonl --mode char3 --k 3
```
