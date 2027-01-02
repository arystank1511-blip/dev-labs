"""Create a deterministic controlled-noise variant of a local mono PCM16 WAV.

Requested SNR is relative to RMS over the complete source including silence.
Noise is seeded Gaussian scaled to the target, rounded/clipped to PCM16;
report measured RMS SNR and clipped samples. No speech generation or model
inference. The new output must not exist; input duration budget is 5M frames.
"""
import argparse
import json
import math
from pathlib import Path
import random
import struct
import wave


def rms(samples):
    return math.sqrt(math.fsum(x*x for x in samples)/len(samples))


def perturb(source,output,snr_db,seed):
    if type(seed) is not int or type(snr_db) not in (int,float) or not math.isfinite(snr_db) or not -20<=snr_db<=80:
        raise ValueError("integer seed and finite SNR in [-20,80] required")
    with wave.open(str(source),"rb") as src:
        count,rate=src.getnframes(),src.getframerate()
        if src.getnchannels()!=1 or src.getsampwidth()!=2 or not 1<=count<=5_000_000:
            raise ValueError("mono PCM16 WAV with bounded positive duration required")
        data=src.readframes(count)
        if len(data)!=2*count:raise ValueError("truncated source")
    samples=struct.unpack(f"<{count}h",data)
    signal=rms(samples)
    if not signal:raise ValueError("silent source has undefined SNR")
    rng=random.Random(seed)
    noise=[rng.gauss(0,1) for _ in samples]
    scale=signal/(10**(snr_db/20)*rms(noise))
    output_samples=[];clipped=0
    for x,n in zip(samples,noise):
        y=round(x+n*scale)
        clipped+=int(y<-32768 or y>32767)
        output_samples.append(max(-32768,min(32767,y)))
    actual=rms([y-x for x,y in zip(samples,output_samples)])
    measured=20*math.log10(signal/actual) if actual else None
    with Path(output).open("xb") as file:
        with wave.open(file,"wb") as dest:
            dest.setnchannels(1);dest.setsampwidth(2);dest.setframerate(rate)
            dest.writeframes(struct.pack(f"<{count}h",*output_samples))
    return dict(seed=seed,sample_rate=rate,frames=count,requested_snr_db=snr_db,
                measured_snr_db=measured,clipped_samples=clipped,signal_rms=signal,output_noise_rms=actual)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("input");p.add_argument("output")
    p.add_argument("--snr-db",type=float,required=True);p.add_argument("--seed",type=int,required=True)
    a=p.parse_args()
    try:r=perturb(a.input,a.output,a.snr_db,a.seed)
    except (OSError,ValueError,wave.Error,EOFError,ZeroDivisionError) as exc:p.exit(2,f"{exc}\n")
    print(json.dumps(r,indent=2))


if __name__=="__main__":main()
