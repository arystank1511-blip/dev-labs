"""Capture local Whisper Tiny inference on newly generated English test speech.

Requires ffmpeg with Flite, faster-whisper, and an explicitly supplied local
model directory (no model download). Plan JSONL id,text. Each utterance is
generated with one Flite voice, then a deterministic noise variant. Saved
JSON records model and WAV digests, capture settings, text and segment times.
No existing person's audio is used; this is synthetic English smoke testing.
"""
import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import wave
from bm25_search import read
from speech_noise_control import perturb


def digest(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()


def validate_plan(rows):
    out=[];seen=set()
    for row in rows:
        key,text=row.get("id"),row.get("text")
        if (not isinstance(key,str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,39}",key)
                or key in seen or not isinstance(text,str) or not text.strip() or len(text)>300):
            raise ValueError("unique safe short ID and nonempty text up to 300 characters required")
        seen.add(key);out.append((key,text))
    if not 1<=len(out)<=30:raise ValueError("require 1..30 utterances")
    return out


def synthesize(text,output,voice):
    if voice not in ("awb","kal","kal16","rms","slt"):raise ValueError("unsupported Flite voice")
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);(folder/"script.txt").write_text(text,encoding="utf-8")
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-nostdin","-f","lavfi",
                        "-i",f"flite=textfile=script.txt:voice={voice}",
                        "-ar","16000","-ac","1","-c:a","pcm_s16le","-n",str(Path(output).resolve())],
                       cwd=folder,check=True,timeout=40)


def load_audio(path):
    import numpy as np
    with wave.open(str(path),"rb") as f:
        if (f.getframerate(),f.getnchannels(),f.getsampwidth())!=(16000,1,2):
            raise ValueError("expected 16kHz mono PCM16")
        frames=f.getnframes();payload=f.readframes(frames)
    if len(payload)!=2*frames:raise ValueError("truncated audio")
    return np.frombuffer(payload,dtype="<i2").astype(np.float32)/32768


def decode(model,path):
    segments,info=model.transcribe(load_audio(path),language="en",beam_size=1,temperature=0,
                                  condition_on_previous_text=False,vad_filter=False)
    # Iterating is essential: faster-whisper decodes lazily.
    rows=[dict(start_ms=round(s.start*1000),end_ms=round(s.end*1000),text=s.text.strip()) for s in segments]
    return dict(hypothesis=" ".join(s["text"] for s in rows),segments=rows)


def audio_metadata(path):
    with wave.open(str(path),"rb") as f:
        return dict(sha256=digest(path),sample_rate=f.getframerate(),frames=f.getnframes(),
                    channels=f.getnchannels(),sample_width_bytes=f.getsampwidth())


def run(plan,model_dir,output,voice="slt",snr_db=0,seed=20270102):
    from faster_whisper import WhisperModel
    plan=validate_plan(plan);model_dir=Path(model_dir).resolve(strict=True);output=Path(output)
    files=("model.bin","config.json","tokenizer.json","vocabulary.txt")
    hashes={file:digest(model_dir/file) for file in files}
    # Only local model assets are permitted.
    model=WhisperModel(str(model_dir),device="cpu",compute_type="int8",
                       cpu_threads=2,num_workers=1,local_files_only=True)
    output.mkdir()
    captures=[]
    for i,(key,text) in enumerate(plan):
        clean=output/f"{key}-clean.wav";noisy=output/f"{key}-noisy.wav"
        synthesize(text,clean,voice)
        noise=perturb(clean,noisy,snr_db,seed+i)
        for variant,path in (("clean",clean),("noisy",noisy)):
            capture=dict(id=key,variant=variant,language="en",reference=text,audio=audio_metadata(path),
                         noise=noise if variant=="noisy" else None,**decode(model,path))
            captures.append(capture)
    return dict(capture_kind="actual_local_asr_on_original_synthetic_tts",
                model_files=hashes,settings=dict(language="en",device="cpu",compute_type="int8",cpu_threads=2,
                      beam_size=1,temperature=0,condition_on_previous_text=False,vad_filter=False,
                      voice=voice,snr_db=snr_db,seed=seed),
                versions=dict(python=platform.python_version(),faster_whisper=version("faster-whisper"),
                              ctranslate2=version("ctranslate2"),
                              ffmpeg=subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0]),
                captures=captures)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("model_dir");p.add_argument("output")
    p.add_argument("--voice",default="slt");p.add_argument("--snr-db",type=float,default=0)
    p.add_argument("--seed",type=int,default=20270102);a=p.parse_args()
    try:r=run(read(a.plan),a.model_dir,a.output,a.voice,a.snr_db,a.seed)
    except (OSError,ValueError,ImportError,RuntimeError,subprocess.SubprocessError,wave.Error,EOFError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))


if __name__=="__main__":main()
