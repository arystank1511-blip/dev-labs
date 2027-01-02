# Local Whisper Tiny synthetic English smoke test (2027-01-02)

This is an actual local inference capture on six original, machine-synthesized
English sentences, once clean and once after controlled Gaussian noise.
It is **not** natural speech, a Russian/Kazakh ASR test, a benchmark of
real-world noise, or proof of general model quality.

## Model and environment

- [Systran/faster-whisper-tiny](https://huggingface.co/Systran/faster-whisper-tiny),
  conversion of [OpenAI Whisper Tiny](https://github.com/openai/whisper),
  model card MIT, pinned revision
  `d90ca5fe260221311c53c58e660288d3deb8d356`.
- `capture.json` contains hashes of all four local model assets
  and each generated WAV. The downloaded weights are 75,538,270 bytes.
- Python 3.12.16, numpy 2.3.5, faster-whisper 1.1.1,
  CTranslate2 4.9.5, ffmpeg 7.1.6 with the
  [Flite synthesis filter](https://www.ffmpeg.org/ffmpeg-filters.html#flite)
  and `slt` voice. See [Flite licenses](https://github.com/festvox/flite/blob/master/COPYING).
  Only original test text was synthesized; no speech corpus, model weights,
  third-party audio or generated WAVs are copied to the repository.
- CPU int8, two threads, forced English, beam size 1, temperature 0,
  no VAD, no previous-text conditioning. Input is decoded locally from
  mono 16kHz PCM16 to float32; this bypasses a PyAV API incompatibility
  encountered with the installed version.
- Seed `20270102+i`, i = utterance position. Requested 0 dB noise SNR,
  measured after PCM quantization/clipping between approximately -0.000002
  and +0.000234 dB; six clipped samples in total.

## Observed results

| Variant | WER | CER | Word/char3 Hit@1 | Complete literal facts |
|---|---:|---:|---:|---:|
| Clean | 6/34 (17.65%) | 16/161 (9.94%) | 6/6 | 5/6 |
| 0 dB synthetic noise | 38/34 (111.76%) | 114/161 (70.81%) | 1/6 | 1/6 |

WER uses the toolkit's default normalization. It can exceed 100% because
insertions count in the numerator. The number "5" instead of "five" is counted
as an edit under that normalization but explicitly accepted in the literal
fact labels.

The clean corpus has all six location hits yet only five complete facts:
"north bus" was decoded as "North West" in the route example. The noisy
corpus retains two of six annotated facts before search but retrieves one;
the formula remains in the noisy check transcript, but no top-ranked
relevant location for its query. Four decoded segment ends exceed the source
duration; the replay flags rather than silently clamps them.

Both lexical methods give the same observed counts on this tiny set. This
is an engineered smoke test, not a model or tokenizer ranking. Evidence
availability is assessed from authored phrase labels, not generated answers
or semantic entailment.

## Replay without weights or audio

From `ml-toolkit`:

    python synthetic_asr_replay.py fixtures/synthetic-asr-en/plan.jsonl fixtures/synthetic-asr-en/queries.jsonl results/whisper-synthetic-en-2027-01-02/capture.json > replay.json

To perform a new capture, install optional dependencies inside a separate
environment with the versions above (the run also required `requests`),
supply the four local model assets from the pinned revision, and call:

    python synthetic_asr_capture.py fixtures/synthetic-asr-en/plan.jsonl /path/to/local-model /path/to/new-output --snr-db 0 --seed 20270102 > capture-new.json

The command never downloads weights. Use a new output directory. Exact
outputs may differ with implementation, dependency, hardware and voice
changes; verify hashes rather than assuming identical captures.
