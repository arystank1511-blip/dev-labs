# Synthetic transcript search and evidence regression

These 12 handwritten snippets and six queries describe fictional lessons,
with eight separately authored literal fact labels. The hypothesis variants
replace both timer durations and two retrieval-trigger words. They are not
recorded speech, model outputs, or real classroom data.

Run from the toolkit:

    python transcript_retrieval_demo.py > transcript-comparison.json

Each configuration executes BM25 at k=1 on reference and hypothesis text.
Window size two uses adjacent same-media snippets (max 1000 ms gap).
Relevance is a location hit on any labeled segment; complete facts require
each annotated phrase in its own source, without a conflicting variant.
A global retained fact is counted before retrieval; a captured-but-unretrieved
fact is distinguished from a fact missing or conflicting across the capture.
No semantic extraction or answer generation occurs.

| Method, window size | Location ref→hyp | Complete ref→hyp | Retrieved facts ref→hyp |
|---|---:|---:|---:|
| Word, 1 | 5→3 / 6 | 4→2 / 6 | 5→2 / 8 |
| Word, 2 | 5→3 / 6 | 5→2 / 6 | 6→3 / 8 |
| Trigram, 1 | 5→4 / 6 | 4→3 / 6 | 5→3 / 8 |
| Trigram, 2 | 6→5 / 6 | 6→3 / 6 | 8→5 / 8 |

Global retained facts are 8/8 in reference and 6/8 after perturbation.
Both timer values become conflicting; the relevant timer locations can
still be found. The two-segment trigram configuration finds the Russian
check location despite a changed trigger word, but not its Kazakh
counterpart. These selected examples are acceptance controls, not an
unbiased benchmark or a model ranking.
