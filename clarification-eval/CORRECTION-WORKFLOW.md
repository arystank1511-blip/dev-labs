# Review and answer corrections

The clarification pipeline supports explicit, partial human input. A
model suggestion, an absent answer or an unresolved conflict cannot
automatically authorize a task. The tools below are offline transport and
validation, not a new model policy or semantic quality benchmark.

## Merge reviewer decisions

If reviewers worked on different subsets of the same queue, retain both
files. Merge against the original requests and predictions:

    python merge_reviews.py requests.jsonl predictions.jsonl first.jsonl second.jsonl --output merged

Every source decision is validated against the current brief and proposal
fingerprint. Identical decisions deduplicate. Conflicting decisions
(including different reasons) stay in `conflicts.jsonl`, omitted from
the merged decisions. Exit 1 means unresolved conflicts, exit 2 invalid
or stale input. After manually resolving, submit a separate decision
file and a new output folder:

    python merge_reviews.py requests.jsonl predictions.jsonl first.jsonl second.jsonl --resolve resolution.jsonl --output resolved

A resolution uses the normal decision shape (id, fingerprint, selected,
reason), and must explicitly explain the choice. The tool does not use
mtime or last-writer-wins.

## Collect answers for reviewed questions

    python answer_queue.py requests.jsonl predictions.jsonl resolved/decisions.jsonl --output questions.jsonl
    python answer_form.py questions.jsonl answers.html

The queue exposes only reviewed question sets; unreviewed and no-question
cases are excluded. The portable HTML form shows the original brief and
localized question templates. Every response kind starts unanswered;
value, delegation and placeholder require an explicit choice. It exports
only entered answers. The answer fingerprint binds the exact reviewed
question set, original brief, language and proposal. Editing any of those
invalidates old answers, even if some individual slots are unchanged;
review them again instead of silently transferring old responses. Exit 1
from answer_queue's export means there are still unreviewed cases. If
there are no questions, the JSONL is empty and no form is needed.

Separate partial answer exports may be combined:

    python merge_answers.py requests.jsonl predictions.jsonl resolved/decisions.jsonl first-answers.jsonl second-answers.jsonl --output combined

Same-slot conflicts are removed from the merged answers while other
valid answers remain. The source files and conflict report retain all
alternatives. Resolve only after an explicit user response (not an
inferred or guessed answer):

    python merge_answers.py requests.jsonl predictions.jsonl resolved/decisions.jsonl first-answers.jsonl second-answers.jsonl --resolve corrected-answers.jsonl --output final-answers

The resolution has the same bound answer row shape as the exported
answers (id, fingerprint, answers). It may resolve selected conflicts;
unresolved slots stay pending. Ordinary answer kind validation still
applies. Prepare the handoff only from these validated answers:

    python answer_queue.py requests.jsonl predictions.jsonl resolved/decisions.jsonl --answers final-answers/answers.jsonl --output first-handoff.json
    python retriage_pack.py first-handoff.json second-pack

The handoff can contain cases waiting for answers or missing a reviewed
prediction. Partial handoff/pack exits 1. Preserve the pending cases
separately and run inference only if the pack has actual prompts.

## Advance a completed second review

Run the second model capture and manual review as documented in the lab
README, using the second pack's requests and prompts. Prefer the bound
answer queue for the second handoff too. An answered slot may genuinely
need clarification again. If the second explicit response changes an
earlier response, record the correction with the case ID, repeated slot
names, and nonempty reason, for example:

    {"id":"example","slots":["city"],"reason":"User explicitly changed the destination."}

Then:

    python advance_round.py first-handoff.json second-handoff.json --corrections corrections.jsonl --output next-round

The second handoff must cover exactly the previously packed cases and
match their canonical structured messages; stale messages fail validation.
Only complete cases advance. The next handoff preserves the original
brief and merged explicit response data without recursively nesting JSON.
Unchanged repeated answers need no correction record. Changed repeated
answers are rejected unless all changed slots are explicitly documented.
History retains old/current responses, corrections and excluded cases.
No output is represented as permission to execute; re-triage is still
required. Partial advancement exits 1 and may produce no new handoff.
The history is a local audit artifact, not cryptographic authentication
of a human reviewer or answer.

## Offline correction demonstration

    python correction_demo.py correction-example

All predictions, review decisions and responses in this example are
handwritten **fictional controls**. There is one review conflict, one
answer conflict, a pending unreviewed case and a documented correction
to a previously answered city in a second round. One case advances,
one remains excluded. To try the portable UI, open answer-form.html;
it contains no preselected response. The example includes original
and corrected artifacts for CLI replay and never performs the route or
file task. No real user responses, model inference or reviewer ratings
are claimed.
