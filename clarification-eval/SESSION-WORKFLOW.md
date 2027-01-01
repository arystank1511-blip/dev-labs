# Offline clarification session snapshots

The earlier workflow separates prediction, human review, explicit answer
collection, and re-triage. A session snapshot packages the current state
without conflating these steps. It contains local user material; do not
publish real snapshots or send them to unrelated recipients.

## One command to inspect a current session

    python session_snapshot.py requests.jsonl predictions.jsonl --output first-snapshot

Supply only real decisions and bound answers when they have been
collected and validated:

    python session_snapshot.py requests.jsonl predictions.jsonl --decisions decisions.jsonl --answers answers.jsonl --output next-snapshot

The output contains:

- the review queue and local review form; proposed slots are advisory;
- reviewed slot predictions and answer queue/form (the form is omitted
  if no reviewed question requires answers);
- complete structured handoff, including explicitly pending cases;
- a re-triage folder whose prompts contain only complete rows, plus the
  label-free request metadata and exclusion manifest;
- a summary and per-file SHA256 manifest.

No existing output is overwritten. All inputs are validated before
serialization. Exit 1 means some cases still require review/answers;
exit 2 means an invalid input or file operation. A case ready for
re-triage is not authorization to execute. The forms start without
confirmed decisions or pre-filled answers. Existing explicit decisions
remain in the source files; import them in the review form if needed.
If no prompt was exported, do not run a model.

## Carry decisions across a changed batch

    python carry_reviews.py old-requests.jsonl old-predictions.jsonl old-decisions.jsonl old-answers.jsonl new-requests.jsonl new-predictions.jsonl --output migrated

The migration validates the previous decisions and bound answers first.
Only unchanged request/proposal fingerprints carry into the new decision
and answer files. Changed brief, language or proposal, and removed
requests, are reported as quarantined. New requests and changed cases
remain pending. Nothing rebinds old responses to new questions. The old
input files stay untouched, so a reviewer can explicitly repeat or
correct their decision. Exit 1 means pending review or quarantine; it is
not a parser failure.

Generate a new snapshot using the carried files; inspect/resolve changed
cases with the local review/answer forms. The migration report lists IDs
and change categories, not copied old answers.

## Verify locally before sharing a synthetic release sample

    python snapshot_audit.py next-snapshot

The audit checks the exact allowlisted file set, SHA256 and byte counts,
rejects links and unsafe manifest entries, and reconstructs the derived
re-triage prompt pack and summary from the saved handoff. Exit 1 means
a detected integrity discrepancy; exit 2 invalid manifest/data. These
are local consistency checks, not authenticated signatures or evidence
that a real reviewer/model generated the content. Keep original source
decisions and answers separately for provenance. JSON input readers
reject duplicate object keys (including nested answer records) and
NaN/Infinity rather than silently accepting ambiguous values.

## Run a complete fictional revision sample

    python revision_demo.py revision-example

The example contains only handwritten **fictional controls**, not model
captures or real human decisions. Before revision, four cases have mock
review and explicit mock city values. One remains unchanged; one brief
changes; one model proposal changes; one request is removed; one is
added. The new snapshot carries only the single unchanged review and
answer. Three current cases remain pending; three previous reviewed
cases are quarantined, including the removed one. Both local snapshots
pass the integrity audit. No inference or task execution is claimed.

Open the generated review form to inspect the revised queue. The raw
fixtures and summary are included for CLI replay; the demo never uses
a network service.
