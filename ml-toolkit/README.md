# ML Toolkit

Dependency-free offline utilities for inspecting synthetic or otherwise
authorized evaluation datasets. Each module has its own CLI and focused unit
tests; run all tests with `cd ml-toolkit && python -m unittest discover -v`.

## Split leakage audit

```text
id,split,text
a,train,Example
b,test,example
c,test,Another sample
```

Save this as a CSV and run `python split_audit.py dataset.csv`. It reports
normalized duplicate groups across splits using NFKC, case folding and
whitespace folding, without printing raw texts. Exit 1 means candidate leaks,
2 invalid data. This misses paraphrases and may over-group cases where case
or formatting matters; inspect the flagged IDs before removing data.

Additional tools document their input and limitations in their module
docstrings; use `python <module>.py --help` for usage.

## Toolkit index

| Utility | Input | Output |
| --- | --- | --- |
| `retrieval_metrics.py` | JSONL query IDs, gold IDs, rank order | hit, recall, MRR, nDCG |
| `threshold_report.py` | CSV scores and binary labels | confusion counts, precision/recall/F1 |
| `calibration_report.py` | CSV probabilities and labels | Brier, ECE, reliability bins |
| `latency_report.py` | CSV operations, durations and status | latency percentiles and failure rates |
| `usage_budget.py` | CSV token counts, explicit rate JSON | cost estimate by model |
| `group_split.py` | CSV record and group IDs | seeded train/test assignments |
| `categorical_drift.py` | two CSV category samples | total variation and new categories |
| `annotation_agreement.py` | CSV paired labels | raw agreement, kappa, confusion |
| `paired_bootstrap.py` | CSV paired scores | mean delta and descriptive interval |
| `jsonl_contract.py` | JSONL and small typed schema | field-level validation findings |
| `experiment_manifest.py` | local root and explicit file paths | byte counts and SHA-256 |
| `evidence_coverage.py` | JSONL fact/evidence IDs | any-fact and all-facts coverage |
| `metrics_dashboard.py` | JSON object of named numbers | standalone HTML report |

For a quick dashboard try saving `{"Hit@3":0.8,"Recall":0.6,"Queries":15}`
as `metrics.json`, then run:

    python metrics_dashboard.py metrics.json dashboard.html

Open the generated file in a browser. Values are provided as numeric data,
not inferred scores, percentages or confidence judgments. The report
uses no external assets, scripts or services.

## End-to-end retrieval report

`python retrieval_demo.py fixtures/retrieval-ru-kk.jsonl demo-output`

This one-command offline demo creates JSON and a portable HTML dashboard in a
new folder. The dataset contains four fictional RU/KK questions, with shared
and partial evidence alternatives. Expected Hit@1 2/4, Hit@3 3/4,
all-facts@3 2/4 and mean fact coverage 62.5%. Language breakdown counts each
case once. These are synthetic acceptance checks, not a real model run.

To compare saved candidate cutoffs rather than re-running a model:

    python retrieval_cutoffs.py fixtures/retrieval-ru-kk.jsonl sweep-output --ks 1 2 3

The synthetic fixture has hit counts 2, 3, 3 and complete fact counts 1, 1, 2
out of four at k=1,2,3. The third result completes ru-1 without adding a hit.
Both JSON and the HTML dashboard use explicit denominators; the report also
identifies queries whose saved candidate list is shorter than the cutoff.

## Offline lexical baseline

    python lexical_benchmark.py fixtures/lexical/corpus.jsonl fixtures/lexical/queries.jsonl fixtures/lexical/gold.jsonl lexical-output

The benchmark runs BM25 before joining the separate relevance labels and
writes rankings, metrics JSON and HTML. On the four fictional RU/KK queries
the exact lexical requests both hit; the two paraphrases both miss, so
Hit@3 and Recall@3 are 2/4. This is a designed demonstration of a lexical
baseline's limitation, not a real-domain quality estimate.

Additional utilities: `text_chunks.py` preserves Unicode source offsets;
`rank_fusion.py` combines aligned rankings; `ranking_join.py` checks query
coverage; `graded_retrieval.py` compares graded rankings; `csv_profile.py`
reports missingness; `duplicate_groups.py` and `stratified_split.py` support
data preparation; `slice_metrics.py` and `paired_sign_test.py` aid evaluation.
Use each CLI with `--help` for input contracts.

## Grounded retrieval lab (one-command replay)

    python grounded_demo.py grounding-output

Open `grounding-output/dashboard.html` to compare word BM25, trigram BM25,
the saved local multilingual-E5-small capture, and RRF. The report separates
retrieval relevance, annotated positive support, explicit contradiction,
conflicting evidence and unknown claims. It also includes manual partial/full
evidence controls and structured directional decisions, separately labeled
from model outputs. No model download or API is needed for the replay.
See [pinned E5 run and limitations](results/e5-2026-12-26/README.md) and
[optional local encoding](E5-LOCAL.md). All examples are fictional controls.

### Exam-cycle date scope (RU/KK)

```sh
python ml-toolkit/date_scope_demo.py /tmp/date-scope-report
```

Run from the repository root with a fresh output directory, then open
`index.html` or inspect `comparison.json`. The lab compares word/character
BM25 with the actual saved multilingual-E5-small ranking capture, using five
original paraphrases of official public documents. In four explicit-year
queries word and E5 rank the correct notice first (4/4), while char3 ranks
the wrong year first twice (2/4); all methods retrieve it within three.
A narrow RU/KK rule parser and manually annotated evidence recover 4/4
correct dates at k=3 and ask for clarification in both unspecified-year
questions. Five separate manual controls include no matching year, missing
closing hour and payment duration. This is a selected regression fixture,
not a general model benchmark, live registration advice, or model-generated
fact extraction.

Tools: `scoped_facts.py` resolves exact family/cycle/field facts and abstains
on uncertainty; `exam_scope_parser.py` parses narrowly scoped exam requests;
`date_scope_eval.py` separates retrieval and answer-value checks.

### Offline support-ticket triage

```sh
python ml-toolkit/support_triage_demo.py /tmp/support-triage-report
```

Open the generated `index.html` (no API, deployment or sign-in). NoteDock
is an invented product; nine knowledge snippets and sixteen paired RU/KK
tickets test version, platform, retired sources, unsupported requests,
ambiguity, confirmation and escalation. Ten tickets have eligible evidence.
Raw word BM25 hits @3 7/10, char3 6/10, saved multilingual E5 9/10.
Scoped policy decisions are correct 13/16, 12/16 and 15/16 respectively.
Filtering the full rankings before truncation using manually supplied
correct scope yields 16/16 decisions on this deliberately selected dataset.
This does not show production quality or teach a model to extract metadata.
Corrupting the platform annotation yields six wrong E5 recommendations
out of ten known-evidence cases; increasing the annotated version leaves
all ten unresolved. The dashboard displays those controls separately.
No actual action is executed.

Supporting commands: `support_policy.py`, `support_rank_filter.py`,
`support_triage_eval.py`. The saved E5 capture includes setup hashes and
all nine ranks; the lexical methods are rerun locally.

### Scope trust decision audit (PaperNest)

Run from the repository root with a fresh output directory:

```sh
python ml-toolkit/scope_trust_demo.py /tmp/papernest-scope-report
```

Open `index.html` to filter the 24 fictional RU/KK tickets by method,
language and outcome. The report uses complete candidate pools, supplied
intent families and structured observations, not retrieval or extraction
accuracy. On this diagnostic challenge, text-first/structured-first/provenance
respectively get 12/24, 16/24, 18/24 exact decisions; wrong recommendations
8, 8, 2; needless questions 0, 0, 4; missed required questions 10, 8, 2.
The narrow parser misses implicit tablet mentions and overreacts to negation
or quoted old versions. These are synthetic author-designed cases, not
independent validation. No action is executed.

### Cross-lab offline release gate

```sh
python ml-toolkit/portfolio_release_check.py
```

This replays the PaperNest decision audit and reads the actual saved
Qwen permission-sensitive capture via the clarification CLI. It applies
explicit fixture-level checks to capture completeness, denominators,
candidate regressions, wrong actions by language and contrast pairs.
The current candidate intentionally fails (exit 1; 4/10 checks pass):
successful capture alone does not make a model or policy safe to ship.
Exit 2 means malformed inputs or tool failure. No deployment occurs.
