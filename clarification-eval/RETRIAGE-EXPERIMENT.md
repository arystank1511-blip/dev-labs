# Re-triage after an explicit response

A first-round reviewer may miss a required slot even after a requested
answer arrives. Conversely, a second-round model may ask again for a
value that the user already supplied. The new fictional RU/KK fixture
isolates these two behaviors.

## Frozen contrast fixture

`fixtures/retriage-contrast.jsonl` contains four scenario families,
each with two languages and two stages (16 cases). Both original
constraints are stated in the initial request. In the one-resolved stage
the prior reviewed set deliberately contains only the first constraint,
so its explicit answer is complete **relative to that set**, but the
initial request still has a second unmet requirement. The all-resolved
stage supplies both values. This is a controlled synthetic mistake by
the first reviewer, not a real rating or a workflow that packs an
unanswered reviewed question.

The fixture is authored before the run. The two formats express the
same intended user-provided facts:

- plain: original request and localized natural-language response;
- structured: original request and explicit response records from the
  actual `retriage_pack.pack` function.

The structured format includes stable English slot identifiers, whereas
plain uses natural-language labels. Both expose the response content;
this compares these practical message representations, not a pure
syntax-only change. The target slot labels, stage, language metadata
and case ID are not sent to the model.

    python retriage_contrast.py fixtures/retriage-contrast.jsonl format-input
    python local_probe.py format-input/plain.jsonl capture-plain --policy original
    python local_probe.py format-input/structured.jsonl capture-structured --policy original
    python retriage_replay.py fixtures/retriage-contrast.jsonl capture-plain capture-structured replay

The two model captures must use the same model, system policy, seed,
decoding, schema and case order. The replay audits all trace rows and
successful predictions; an incomplete capture produces no paired
comparison. The report separates exact slot sets, missed remaining
blockers, repeated answered slots, unrelated requests and both-stage
exact contrasts. Never-ask obtains 8/16 independent exact cases but
misses all eight remaining blockers and has zero both-stage successes.
Always re-asking both original slots misses none but repeats every
answered slot and also has zero both-stage successes.

## Review actual re-triage predictions

A re-triage prediction remains advisory. A repeated slot can be
legitimate if an answer is insufficient; this synthetic fixture uses
explicit responses intended to resolve the annotated slots, but actual
review should consider context.

The replay folder contains a local, ungraded `review.html` and
`review-queue.jsonl` for the structured arm. The form separates the
original brief and previous explicit responses, preserving their raw
serialized message and fingerprint. It never marks a decision reviewed
automatically. The answer form uses the same readable context; this is
a display-only change, not a rewrite of the model input.

For a real local handoff instead of the synthetic fixture:

    python retriage_bundle.py handoff.json second-pack second-capture/predictions.jsonl second-review

This validates the handoff against the exact prepared prompts,
manifest, and language/request metadata, then emits the review queue,
HTML (if at least one case is eligible) and report of repeated/new
slots. A missing prediction remains explicit in the queue and exits
1; invalid/stale inputs exit 2. Excluded cases remain visible in the
report. No human score or task authorization is inferred.

## Actual Jan 2 result

The [saved matched Qwen run](results/qwen-retriage-2027-01-02)
returned 16/16 valid responses in both representations. Overall exact
matching increased 3/16→7/16, and repeated answered slots fell
13/24→3/24. Unrelated asks fell 25→0. However, missed remaining blockers
increased 2/8→7/8; full-stage exact increased 3/8→7/8 while partial-stage
exact remained 0/8. Neither representation passed both variants of
any of the eight stage contrasts. Report the remaining-blocker tradeoff
rather than treating fewer questions as a comprehensive improvement.
No semantic review score, population-level claim or production
authorization is supported.
