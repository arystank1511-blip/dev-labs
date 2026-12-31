"""Inspect explicitly named local PCM WAV files for dataset readiness.

Writes metadata and file SHA-256, validates frame payload length, reports
sample rate/channel count violations against supplied profile. Only paths
relative to the given root are accepted; escaping symlinks rejected. WAV
header/payload checks do not establish speech, clipping or transcription.
Output includes relative paths and must remain in the appropriate audience.
"""
import argparse
import hashlib
import json
from pathlib import Path
import wave


def inspect(root,names,sample_rate=None,channels=None):
    root=Path(root).resolve(strict=True);seen=set();details=[]
    for limit in (sample_rate,channels):
        if limit is not None and (type(limit) is not int or limit<1):
            raise ValueError("positive integer profile values required")
    for name in names:
        path=Path(name)
        if path.is_absolute() or ".." in path.parts or path.as_posix() in seen:
            raise ValueError("unique relative paths required")
        seen.add(path.as_posix())
        target=(root/path).resolve()
        if not target.is_relative_to(root):raise ValueError("escaping path")
        result=dict(path=path.as_posix(),problems=[])
        if not target.is_file():
            result["problems"].append("missing_file")
        else:
            try:
                with target.open("rb") as f:
                    digest=hashlib.sha256()
                    for block in iter(lambda:f.read(1024*1024),b""):digest.update(block)
                    f.seek(0)
                    with wave.open(f,"rb") as audio:
                        rate,count,width,frames=(audio.getframerate(),audio.getnchannels(),
                                                 audio.getsampwidth(),audio.getnframes())
                        if min(rate,count,width)<1:raise wave.Error("invalid WAV metadata")
                        expected=frames*count*width
                        read_bytes=0
                        while True:
                            payload=audio.readframes(8192)
                            if not payload:break
                            read_bytes+=len(payload)
                        result.update(sha256=digest.hexdigest(),sample_rate=rate,channels=count,
                                      sample_width_bytes=width,frames=frames,duration_seconds=frames/rate,
                                      decoded_pcm_bytes=read_bytes)
                        if expected!=read_bytes:result["problems"].append("payload_length")
                        if not frames:result["problems"].append("empty_audio")
                        if sample_rate is not None and rate!=sample_rate:result["problems"].append("sample_rate")
                        if channels is not None and count!=channels:result["problems"].append("channels")
            except (OSError,EOFError,wave.Error):
                result["problems"].append("unreadable_wav")
        details.append(result)
    if not details:raise ValueError("no input paths")
    flagged=sum(bool(r["problems"]) for r in details)
    return dict(passed=flagged==0,files=len(details),flagged=flagged,details=details)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root");p.add_argument("paths",nargs="+")
    p.add_argument("--sample-rate",type=int);p.add_argument("--channels",type=int);a=p.parse_args()
    try:r=inspect(a.root,a.paths,a.sample_rate,a.channels)
    except (OSError,ValueError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2));return int(not r["passed"])


if __name__=="__main__":raise SystemExit(main())
