# Clarification Eval

A small offline CLI to compare a prompt assistant's clarifying questions against labeled examples. It evaluates which information slots were asked about, not writing quality.

## Run

Python 3.10+, no third-party dependencies.

    python eval.py expected.jsonl predicted.jsonl
    python -m unittest -v

Compare two prediction files on exactly the same cases:

    python eval.py expected.jsonl predicted.jsonl --baseline baseline.jsonl

The comparison returns both scores and candidate-minus-baseline deltas. A positive delta in missed or unnecessary slots (`fn` or `fp`) is worse. Per-case transitions list fixes, regressions, and changes that leave a case wrong. The synthetic comparison keeps exact match at 1/2 but fixes the Russian example and regresses on the Kazakh one.

The included examples are fictional and the predictions are handwritten. The sample should give one exact case out of two and one unneeded question. This is a demonstration, not a model benchmark.

## Architecture

JSONL gold labels and predictions → validation and exact case-ID matching → per-slot precision/recall, per-case exact match and an error list. Undefined ratios are JSON null. Exit 2 means invalid input, not a poor score.

For a real comparison, run both candidates on the same held-out prompts, map each question to a slot with one fixed labeling guide, and supply separate prediction files. Report results by language once there are enough cases. Never use private project data as a fixture.

## Language breakdown

Add `--by-language` to a single run or a baseline comparison. Each gold row needs a nonempty `language` tag (for example `ru` or `kk`); predictions are matched by case ID and need no tag. The output keeps the overall scores and adds a `by_language` result with case counts. Missing language metadata is an input error only when the breakdown is requested.

    python eval.py expected.jsonl predicted.jsonl --baseline baseline.jsonl --by-language

In the included two-case synthetic fixture, exact matches change by +1 for Russian and -1 for Kazakh, cancelling out overall. With one case per language this only demonstrates reporting, not relative model quality.

## Paired Russian–Kazakh fixture

[`fixtures/paired-ru-kk.jsonl`](fixtures/paired-ru-kk.jsonl) has six fictional intents, each expressed once in Russian and once in Kazakh. Four pairs need clarification; two can proceed as written. Use it for repeatable smoke checks, not to infer population-level language or model quality. Since the labels are public, don't show this file to the evaluated system or use it to tune a model you then claim to evaluate independently.

1. Export only each row's `id` and `brief`. Run both candidates on the same briefs, with identical context and no answer labels.
2. Map the questions they actually ask to `{"id":"ru-deadline","predicted":["date"]}` rows. Freeze the slot vocabulary and mapping before scoring. Use an empty array if there is no question. Deduplicate paraphrases of the same question.
3. Label as expected only slots that block satisfying an explicit requirement. Here they are `date` (exact reminder date), `recipient` (name required in the message), `language` (user-owned output language choice), and `length` (incompatible required word counts). Map other distinct question topics to their own stable slot names so the evaluator counts them as unnecessary; don't silently drop them.
4. Score with `python eval.py fixtures/paired-ru-kk.jsonl predictions.jsonl --by-language`. Add `--baseline earlier.jsonl` for a comparison. Report the case counts along with exact matches and missed/unnecessary slots, and inspect disagreements pair by pair.

### Compare outcomes for the same intent

    python eval.py fixtures/paired-ru-kk.jsonl predictions.jsonl --by-language --by-pair

`--by-pair` groups by `pair` and reports matched slots in both languages,
Russian only, Kazakh only, or neither, with the affected pair IDs. For example,
two systems can both get 3/6 cases right per language, yet one can get both
languages right on three intents while the other gets both right on none.
A comparison with `--baseline` also reports candidate-minus-baseline counts.

Each pair must contain one `ru` case and one `kk` case with the same gold slots.
Missing, duplicate, or incompatible pair members make this report an input
error; the existing unpaired commands still work without pair metadata.

### Export prompts and a baseline

    python prepare.py run

This creates a new directory with `prompts.jsonl` (only IDs and briefs),
`never-ask.jsonl` (explicit no-question predictions), and `report.json`.
The public fixture should give 4/12 exact and 8 missed slots. This is a
deterministic baseline, not a model. A failed model call or parse is not an empty
prediction: retry or report the failure instead of replacing it with `[]`.

To check already-captured candidate predictions against a reference:

    python eval.py fixtures/paired-ru-kk.jsonl candidate.jsonl --baseline reference.jsonl --by-pair --fail-on-regression

The gate exits 1 if exact matches decline, missed slots increase, or needless
slots increase in any language. It still writes the JSON report. Bad input
exits 2. For PRs, CI tests the gate offline; it evaluates actual predictions
only when both `predictions/reference.jsonl` and `predictions/candidate.jsonl`
are present in this lab. Keep a private holdout and its outputs out of the
public repo and run the same command on them locally.

### Run a local policy comparison

Use the same llama.cpp server, weights, chat template, and decoding for both
arms. The server must already be listening on loopback (default port 8080).
Choose labeled tasks using the probe's fixed slot vocabulary:
`duration`, `budget`, `city`, `source`, `language`, `recipient`, `format`, `other`.
The public scoring fixtures use additional slots and are not a model benchmark.

    python prepare.py probe-input --gold private-gold.jsonl
    python local_probe.py probe-input/prompts.jsonl arm-a --policy original
    python local_probe.py probe-input/prompts.jsonl arm-b --policy blockers-only
    python eval.py private-gold.jsonl arm-b/predictions.jsonl --baseline arm-a/predictions.jsonl --by-language --by-pair

The second arm adds one decision rule: ask only when a hard requirement is
blocked. Explicitly allowed placeholders and delegated choices are not
blockers. Only the brief is sent to the local server; IDs stay in the output
for matching. Failed requests or invalid output appear in a separate trace,
never as an empty prediction. Compare only complete runs. This measures slot
selection, not the wording of questions or fidelity of generated prompts.

### Check final prompt retention (RU/KK)

Question selection and preserving the user's answer are different checks.
Capture the final prompt after clarification (or after proceeding without a
question) as JSONL records with `id` and `prompt`. Keep the contracts separate
from model inputs. Use the same synthetic request in both languages: write a
school exhibition invitation. In p01/p02 the exact date is required and the
user supplies 2027-01-18. In p03/p04 a placeholder is explicitly permitted; the
prompt should keep [дата] or [күн], without inventing a concrete date.

    python prompt_check.py fixtures/prompt-contracts.jsonl fixtures/prompt-good.jsonl
    python prompt_check.py fixtures/prompt-contracts.jsonl fixtures/prompt-bad.jsonl

The examples are hand-written, not model outputs: expect 4/4 and 0/4
respectively. The checker reports missing case-sensitive literals and ISO-style
dates not listed among the required literals, by language and case. Exit 0
means all passed, 1 means a check failed, and 2 means input was invalid. This
does not verify that a question was asked or evaluate overall prompt quality.
Contracts with `"forbid_local_dates": true` also flag common non-ISO date
mentions even when the placeholder is present, e.g. `18 января`,
`18 қаңтарда`, `қаңтардың 18-і`, or `18.01.2027`. These matches are reported
separately as `unexpected_local_dates`. This is an opt-in heuristic for
placeholder-only cases: it deliberately does not replace the exact ISO
requirement in p01/p02, recognize every date phrasing (e.g. a day in words),
or decide whether a date mention was negated. No live app or model is called.


### Detect conflicting dates in exact-date prompts

An exact literal can survive in a note while the actual instruction asks
for a different date. For date-required cases, opt in with
`"check_local_conflicts": true` (incompatible with `forbid_local_dates`).
The checker compares recognized local dates against permitted ISO dates.
A matching month and day count as consistent when the year is unspecified;
an explicit year in a dotted date or common RU/KK year phrase must also agree.
It still requires the ISO literal. Conflicting mentions are reported separately
as `conflicting_local_dates`, including their recognized year if available.

    python prompt_check.py fixtures/prompt-contracts.jsonl fixtures/prompt-conflict.jsonl

The synthetic controls pass; the two conflicting exact-date cases fail even
though each contains the correct ISO date. This is a conservative mention
heuristic, not a semantic judge: it doesn't know which dates are instructions,
examples, corrections or negated dates, and doesn't parse all formats or
relative dates like tomorrow. Use human review for those cases.

### Compare final prompts from a local model

With a llama.cpp server listening on loopback, run both policies on the same
briefs, weights and decoding:

    python prompt_probe.py fixtures/prompt-briefs.jsonl capture-basic --policy basic
    python prompt_probe.py fixtures/prompt-briefs.jsonl capture-retain --policy retain
    python prompt_check.py fixtures/prompt-contracts.jsonl capture-basic/outputs.jsonl
    python prompt_check.py fixtures/prompt-contracts.jsonl capture-retain/outputs.jsonl

The capture reads only `id` and `brief`, sends the brief without an ID or
scoring contract, and records valid prompts and errors separately. The second
policy explicitly instructs the model to preserve dates and placeholders.
Use the generated files only if both captures complete; never turn a request
error into a blank prompt. The four synthetic briefs share one task template
and represent the point after clarification or the decision to use a
placeholder. This is not a multi-turn check, a benchmark of overall quality,
or a run of the separate «Диалог» application.

A Dec 19 offline smoke run with Qwen2.5-0.5B-Instruct Q4_K_M and llama.cpp
b6500 returned four valid captures per policy. The literal/date checks passed
3/4 with basic and 4/4 with retain (RU 1/2 → 2/2, KK 2/2 → 2/2). Basic dropped
the Russian `[дата]` placeholder. Retain copied all four briefs verbatim:
higher retention here **did not** mean better rewriting. This tiny synthetic
run is evidence of that tradeoff, not a model ranking or a quality gain.

### Spot copied briefs without grading rewrite quality

Add `--briefs` to report echo counts, case IDs and RU/KK breakdown:

    python prompt_check.py fixtures/prompt-contracts.jsonl capture-retain/outputs.jsonl --briefs fixtures/prompt-briefs.jsonl

An echo is an exact match after NFC normalization, whitespace folding and
removal of one enclosing Markdown fence. This does not change the original
text checked for dates/placeholders, pass counts or exit status. IDs must
match across the three files. An already actionable brief may need no rewrite;
a non-echo can still be wrong. In synthetic controls, a valid exhibition
prompt and an incorrect concert prompt with the right date both pass the
literal check and both count as non-echoes.

For manual review, ask separately: (1) does the output request the intended
artifact and topic? (2) does it give the next model a direct instruction,
rather than describe the need for a prompt? (3) are all supplied constraints
kept without inventing facts? Mark an unchanged actionable brief separately
from an unchanged indirect brief. Do not use the echo count as a quality gate.

### Review indirect and already-actionable briefs without policy labels

The eight synthetic inputs pair indirect requests with direct instructions
for the same task in Russian and Kazakh (math test notice, release note).
Compare `retain` and `direct` using the same server, decoding and input order.
The new arm only adds a clause: turn indirect briefs into direct instructions
and leave already-actionable ones alone unless they need an edit.

    python prompt_probe.py fixtures/review-briefs.jsonl capture-retain --policy retain
    python prompt_probe.py fixtures/review-briefs.jsonl capture-direct --policy direct
    python blind_review.py fixtures/review-contracts.jsonl fixtures/review-briefs.jsonl capture-retain/outputs.jsonl capture-direct/outputs.jsonl review-packet

Share only `review-packet/review.jsonl` with a reviewer who has not seen the
arm assignments; keep `key.jsonl` separate until scores are fixed. A/B position
is seeded and balanced within each language. Rate each output independently:
intended artifact/topic, direct actionability, and preservation of all supplied
constraints without invented details. A copied but already actionable brief
can pass; a concert prompt with the right date still fails intent. Both
outputs can pass or both can fail. Report counts by language and brief form,
not a quality ranking from eight examples. This does not score outputs
automatically or call the separate «Диалог» app.

A Dec 21 smoke run (Qwen2.5-0.5B-Instruct Q4_K_M, llama.cpp b6500)
returned 8/8 valid captures per arm. Both passed the literal checks on 6/8
(RU 2/4, KK 4/4). An assistant reviewed the label-hidden pairs before
opening the key: intent 8/8 and actionability 6/8 for each arm; all three
rubric checks passed on 4/8 for retain and 5/8 for direct. The only
difference under this rubric was one already-direct Russian release brief:
direct retained the URL-filter change and the instruction not to invent new
features, which retain dropped. Actionability on indirect briefs stayed
2/4 for both. This is one assistant rating of eight synthetic examples,
not human validation or evidence of a general quality gain.

### Decode completed blind reviews

After freezing ratings, save one JSONL row per review ID, for example:

```json
{"id":"review-001","A":{"intent":1,"actionability":0,"retention":1},"B":{"intent":1,"actionability":1,"retention":1}}
```

Run `python score_review.py review-packet/key.jsonl scores.jsonl`. It checks
that every row is present exactly once, decodes A/B, counts each rubric
dimension and all-pass results separately by language, and distinguishes
both-good from both-bad pairs. It does not assign scores or turn an assistant
review into a human evaluation.

### Test a matched pair of rewriting examples

The `example` arm adds only a Russian/Kazakh pair of worked examples about
a meeting agenda (not the evaluated tasks). Compare it to `direct` with the
same model, decoding, and `fixtures/review-briefs.jsonl`:

    python prompt_probe.py fixtures/review-briefs.jsonl capture-direct --policy direct
    python prompt_probe.py fixtures/review-briefs.jsonl capture-example --policy example
    python blind_review.py fixtures/review-contracts.jsonl fixtures/review-briefs.jsonl capture-direct/outputs.jsonl capture-example/outputs.jsonl review-named --arms direct example
    python score_review.py review-named/key.jsonl scores.jsonl --arms direct example

The last two commands are valid only for complete captures and fixed scores.
The reviewer gets only the sheet, not the policy labels or key. Named arms
also work with the original retain/direct defaults.

Dec 23 offline smoke run using Qwen2.5-0.5B-Instruct Q4_K_M and llama.cpp
b6500: direct returned 8/8 valid JSON responses, example 7/8. One Kazakh
indirect task produced a repetitive unterminated JSON string. The trace
retains that error; the blind-review command correctly refuses the incomplete
capture. This is a failed complete-pair comparison, not evidence of a gain
in semantic rewrite quality. Do not drop the failed row to inflate scores.

### Capture transport diagnostics before changing prompt policy

Both loopback probes now retain `finish_reason` and the reported token counts
in each trace, including errors; absent metadata is null, not zero. The
final-prompt probe accepts `--max-tokens` (default 256). Change the cap in
both arms and keep the original captures, rather than excluding failures.

Dec 24 replay on the same eight cases, Qwen2.5-0.5B-Instruct Q4_K_M,
llama.cpp b6500, direct vs example, fixed decoding and seed:

| Completion cap | Direct valid | Example valid | Example invalid case |
| --- | --- | --- | --- |
| 256 | 8/8 | 7/8 | k01-indirect: finish_reason=length, 256 completion tokens |
| 384 | 8/8 | 7/8 | k01-indirect: finish_reason=length, 384 completion tokens |

Both failures were unterminated repetitive JSON; all other calls had
finish_reason=stop. The extra cap did not resolve this sample. It confirms the
reported stopping condition, not why the model became repetitive or a general
quality effect. We do not score seven survivors as a complete comparison.

To summarize reliability without copying raw model responses:

    python trace_summary.py fixtures/review-briefs.jsonl capture-example/trace.jsonl

The utility requires every requested case, including failures, and reports
request vs response errors, finish reasons, and token totals with the number
of observations per field. Old traces without metadata remain supported;
missing usage is not counted as zero.

### Compare reliability before reviewing semantic quality

    python capture_comparison.py fixtures/review-contracts.jsonl capture-direct capture-example

This validates that every expected ID has a trace and that each successful
trace's JSON exactly matches its saved output. It reports both-valid,
left-only, right-only and both-failed counts overall and by language, with
case IDs and finish reasons for failed pairs. Exit 1 means an incomplete
pair set, not a poor semantic score; exit 2 means invalid or inconsistent
inputs. All-failed captures are retained (an empty outputs file is valid
only if every trace records failure).

The review fixture now explicitly records `form` (direct or indirect).
When supplied on all contracts, the blinded review balances A/B positions
within each language/form stratum; the metadata stays in the hidden key,
not the sheet. Decoded scores report `form:direct`, `form:indirect` and
`ru:direct` etc. alongside overall and language totals. Older unstratified
keys remain supported. This separates copying an already-ready instruction
from failing to rewrite an indirect request.

### Try conversation-turn demonstrations

    python prompt_probe.py fixtures/review-briefs.jsonl capture-dialogue --policy dialogue
    python capture_comparison.py fixtures/review-contracts.jsonl capture-direct capture-dialogue

Unlike the prose `example` policy, `dialogue` provides the same two
worked examples as alternating user/assistant message turns, with the
assistant examples encoded in the target JSON format. The system prompt
is identical to `direct`; the target brief remains last without an ID or
contract. The changed formatting and message positions are a hypothesis,
not a demonstrated quality improvement. Use a complete capture comparison
before building a blind review, and keep the same cap across arms.

The Dec 27 actual Qwen2.5-0.5B-Instruct Q4_K_M run (llama.cpp b6500,
seed 42, cap 256) found 8/8 direct, 7/8 prose example, and 8/8 dialogue
valid responses. The direct/dialogue literal checks were 6/8 and 8/8,
respectively; the Kazakh indirect prompt still echoed the input in the
dialogue arm. The full [saved captures and replay](results/qwen-dialogue-2026-12-27)
include the malformed prose response and exact runtime/model hashes.
This is a small synthetic format-and-literal comparison, not semantic
quality or production evidence.

### Check explicit placeholder allowlists

On a contract, opt in with `"check_placeholders": true` to reject extra
bracketed word tokens that do not appear among its required literals. This
also distinguishes a required standalone placeholder from an inline
Markdown link label. For example, `[күн] [орын]` with only `[күн]` allowed
reports `[орын]` as unexpected; exact-date contracts may allow no
placeholders. The conservative token pattern allows bracketed words with
interior spaces/hyphens. It does not identify arbitrary placeholder
syntaxes, and shortcut Markdown labels or bracket citations may be flagged;
use it only for contracts with a known bracket-token convention.

### Replay review diagnostics without pretending to grade meaning

A literal check can pass even when the surrounding instruction is damaged.
The Dec 28 replay uses the already-saved Dec 27 Qwen outputs, not a new
model run. The new `fixtures/review-clauses.jsonl` annotates explicit
constraints with alternative token sequences. These annotations were
developed **after** inspecting the public captures, so the replay is a
diagnostic, not a held-out benchmark. Token matching ignores case,
canonical Unicode differences and punctuation; it cannot understand
negation, paraphrases, inflection or entailment.

    d=results/qwen-dialogue-2026-12-27
    python clause_evidence.py fixtures/review-clauses.jsonl "$d/dialogue/outputs.jsonl"
    python language_surface.py fixtures/review-contracts.jsonl fixtures/review-briefs.jsonl "$d/dialogue/outputs.jsonl"
    python diagnostic_transitions.py fixtures/review-contracts.jsonl fixtures/review-clauses.jsonl fixtures/review-briefs.jsonl "$d/direct/outputs.jsonl" "$d/dialogue/outputs.jsonl"

The language-surface check flags novel tokens with Kazakh-specific
letters in a Russian output and novel mixed Latin/Cyrillic tokens.
It excludes tokens already present in the brief (for example URL or a
name), is deliberately not a language classifier, and does not infer
wrong language from a Kazakh output without distinctive letters.
Neither surface diagnostic exits nonzero simply for flagged evidence.

The [saved paired diagnostic replay](results/qwen-dialogue-2026-12-27/diagnostic-review-2026-12-28.json)
retains all eight cases. Direct had 6/8 literal passes and 26/28 annotated
clause surface matches; dialogue had 8/8 and 21/28, respectively.
Two clause matches appear in dialogue that were missing in direct, while
seven no longer match. Four dialogue literal-pass cases lack at least one
annotated surface phrase; two indirect briefs echo the source, and one
Russian output gains an orthographic flag. In particular, r02-indirect
keeps the supplied date but loses the annotated URL-storage and
no-new-features evidence and has novel Kazakh-marked tokens. In contrast,
r01-indirect gains the required placeholder and the no-invented-score
phrase. None of these observations is an automatic quality judgment:
matched phrases can be negated or incidental, and absent phrases can be
valid paraphrases. The report never combines diagnostics into a quality
score and does not include a blind reviewer rating.

### Fill a genuinely blind review offline

    d=results/qwen-dialogue-2026-12-27
    python blind_review.py fixtures/review-contracts.jsonl fixtures/review-briefs.jsonl "$d/direct/outputs.jsonl" "$d/dialogue/outputs.jsonl" review-fresh --arms direct dialogue
    python review_form.py review-fresh/review.jsonl review-fresh/form.html

Open the generated HTML locally. It contains only the review sheet, uses
no network or external assets, and rejects accidental hidden-key fields.
All A/B rubric choices start blank; every choice is required before export.
After rating, save the downloaded scores.jsonl and decode with the private
review key:

    python score_review.py review-fresh/key.jsonl ~/Downloads/scores.jsonl --arms direct dialogue

A reviewer must actually fill the form. There are no automatically selected
ratings. The reviewer should not have seen the source captures, diagnostics
or policy assignments. The generated form and scores remain separate from
the public saved captures.

### Test permission-sensitive clarification

The new [contrast fixture](fixtures/clarification-contrast-ru-kk.jsonl)
contains five scenario families (budget, missing source, recipient, city,
duration), each in RU and KK with a hard blocker and an explicitly
allowed/delegated/placeholder variant. All 20 synthetic briefs and labels
were fixed before the Dec 29 model run. These new prompts were not used to
change the two tested policies. The paired variants ask whether a model
responds to changing user permission, not just whether it recognizes a
category name.

    g=fixtures/clarification-contrast-ru-kk.jsonl
    python prepare.py contrast-input --gold "$g"
    python local_probe.py contrast-input/prompts.jsonl capture-original --policy original
    python local_probe.py contrast-input/prompts.jsonl capture-blockers --policy blockers-only
    python slot_capture_audit.py contrast-input/prompts.jsonl capture-original
    python slot_capture_audit.py contrast-input/prompts.jsonl capture-blockers

The audit compares every requested ID, parses successful raw responses
using the probe's own parser, and requires the saved prediction list to
match. An all-failed capture is not an empty-slot baseline. Exit 1 reports
an incomplete capture; exit 2 indicates invalid data. Only compare
complete captures using the evaluator.

    python contrast_eval.py "$g" capture-original/predictions.jsonl
    python contrast_eval.py "$g" capture-blockers/predictions.jsonl
    python eval.py "$g" capture-blockers/predictions.jsonl --baseline capture-original/predictions.jsonl --by-language --by-pair

The contrast report gives ten paired decisions and five four-cell
families. A contrast succeeds only when the exact predicted slot set for
the blocked variant is correct and there is no question for the allowed
variant. "Always ask the family slot" detects every blocker but fails
all ten contrasts; never-ask gets all ten allowed cases right but likewise
fails every contrast. The report counts these distinct errors separately.
These deliberately matched cases evaluate slot selection, not general
language understanding, task completion or whether a question is natural.

### Use predictions in a reviewable clarification loop

`triage_plan.py` consumes requests containing id, brief and language
(`ru` or `kk`) and the actual slot prediction file, not the gold labels.
It creates stable localized question templates for predicted slots. The
output is only a checklist for review: a valid but mistaken prediction
may list unnecessary questions or miss blockers; no question is not
approval to execute a task.

    python triage_plan.py "$g" capture-blockers/predictions.jsonl > checklist.json

For this demo the gold fixture doubles as request metadata, but the tool
does not read expected labels. For real use keep request metadata separate.
Missing predictions explicitly require review (exit 1), rather than
assuming the model wanted to proceed.

After the user responds, record those answers as JSONL keyed by case ID,
for example:

    {"id":"demo","answers":{"city":{"kind":"value","value":"Астана"},"budget":{"kind":"delegated"}}}

The three supported kinds are value (with nonempty value), delegated
(without value) and placeholder (with nonempty value). Record only
explicit responses; don't invent a budget, accept a made-up source or
treat silence as delegation. Then prepare a re-triage handoff:

    python resume_brief.py requests.jsonl predictions.jsonl answers.jsonl

The handoff preserves the original brief, language and structured user
responses. It rejects responses for unrequested slots, leaves cases
waiting if requested responses are missing, and marks completely
responded cases ready for re-triage, not ready for execution. This
provides a reviewable state boundary for an interactive assistant.

The [Dec 29 frozen-fixture replay](results/qwen-contrast-2026-12-29)
uses actual Qwen2.5-0.5B-Instruct Q4_K_M captures and unchanged original
and blockers-only policies. Both completed 20/20 cases, but exact
matching fell 6/20→4/20 and unnecessary slots rose 24→29 (missed slots
7→7). Neither policy got both variants exact on any of the ten paired
contrasts. This negative result argues for retaining a manual review
boundary before turning predictions into questions, not for silently
treating malformed or absent outputs as no clarification. The new fixture
was fixed before this run and was not used to retune the policies.

### Review, correct and re-triage a clarification queue

The slot predictor is not the authority on which questions are required.
The Dec 29 replay found missed blockers and needless questions on both
tested policies. The workflow below gives an operator a practical review
boundary; no answer is invented and no task execution is implied.

    python slot_review.py requests.jsonl predictions.jsonl --output queue.jsonl
    python slot_review_form.py queue.jsonl review.html

The queue contains the original brief, language, proposed slots and a
fingerprint of the request/proposal. Unavailable predictions remain
distinct from genuine empty predictions. Open the standalone HTML file
locally. Select the slots that actually block the task, explain changes
(or a manual decision for an unavailable prediction), and mark only
reviewed cases confirmed. Proposal checkboxes can start selected, but
confirmation always starts unchecked. Export explicitly confirmed
decisions as JSONL; an earlier valid decision file can be imported to
restore partial progress. No network, external assets or browser storage
are used. Import checks all rows before modifying the form.

    python slot_review.py requests.jsonl predictions.jsonl --decisions decisions.jsonl --output reviewed.jsonl
    python triage_plan.py requests.jsonl reviewed.jsonl

The validator rejects stale fingerprints when the brief, language or
model proposal changes. Editing or manually filling a missing proposal
requires a reason. A partial decision file exports only reviewed
predictions and exits 1 with pending IDs, while invalid data exits 2.
The checklist marks unreviewed cases as missing predictions. A human
review is an explicit slot decision, not proof of authorization.

After collecting the actual user's responses, keep them separate from
initial requests and reviewed predictions:

    python resume_brief.py requests.jsonl reviewed.jsonl answers.jsonl > handoff.json
    python retriage_pack.py handoff.json second-pack
    python local_probe.py second-pack/prompts.jsonl second-probe --policy original
    python slot_capture_audit.py second-pack/prompts.jsonl second-probe
    python retriage_review.py handoff.json second-pack second-probe/predictions.jsonl
    python slot_review.py second-pack/requests.jsonl second-probe/predictions.jsonl --output second-queue.jsonl
    python slot_review_form.py second-queue.jsonl second-review.html

Only cases with complete explicit responses are packed for a second
triage. The model-compatible user message contains a JSON object with
the exact original request and structured responses. It does not
contain scoring labels or automatic approval. A separate manifest lists
excluded cases and SHA256 fingerprints of prepared user messages; the
review report rebuilds the pack to reject changes in the handoff. Partial
packs exit 1; if no cases were exported, do not run model inference.
Use the second capture audit to verify completeness. The manifest is
a consistency check, not cryptographic proof that a model actually saw
the message; retain raw captures and run configuration.

The second review distinguishes repeated answered slots, newly requested
slots, missing predictions and excluded cases. A repeated slot may be
a valid clarification if the user's answer was insufficient; review
rather than automatically discarding it. Even an empty new prediction
must be reviewed; every result remains advisory. The structured-message
format is a transport experiment, not a measured policy improvement.

Run a self-contained, offline, one-command workflow example:

    python workflow_demo.py workflow-example

Open `workflow-example/first-review.html` and
`workflow-example/second-review.html`. The example uses **fictional,
handwritten controls**, not generated predictions, real user answers
or real reviewer ratings. Four requests demonstrate a wrong proposal
corrected by an explicit mock review, a missing capture manually
reviewed, a legitimate no-question case, and an unreviewed case. Three
are marked reviewed in the saved mock decision file; two reach the
second triage, one waits for an answer and one remains unreviewed. The
second mock capture requests an already-answered slot and a new slot
for inspection. No model is required and nothing executes the original
tasks. The saved HTML forms still start with zero confirmed decisions;
import the supplied mock decisions only to exercise the interface.
