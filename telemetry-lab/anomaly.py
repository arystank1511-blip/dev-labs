"""Causal rolling median/MAD temperature deviations; not a trained detector.

Only previous contiguous healthy, nonflagged samples enter the baseline.
Missing/fault/conflicting slots reset it. A minimum Celsius deviation avoids
zero-MAD division and makes the threshold explicit, not statistically calibrated.
"""
import math
import statistics
from collections import defaultdict


def score(slots,lookback=4,min_history=3,z_threshold=3.5,min_delta=2.0):
    if type(lookback) is not int or type(min_history) is not int or not 1<=min_history<=lookback:
        raise ValueError("invalid history size")
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in (z_threshold,min_delta)):
        raise ValueError("positive finite thresholds required")
    history=defaultdict(list);previous={};results=[]
    for slot in slots:
        s=slot["sensor"]
        if s in previous and slot["at"]<=previous[s]:raise ValueError("strictly increasing slots per sensor required")
        previous[s]=slot["at"]
        prior=history[s]
        result=dict(slot,anomaly=False,baseline=None,mad=None,threshold=None,score_state="not_measured")
        if slot["state"]!="ok":
            if slot["state"]!="pending":prior.clear()
        elif len(prior)<min_history:
            result["score_state"]="warmup";prior.append(slot["value"])
        else:
            baseline=statistics.median(prior);mad=statistics.median(abs(v-baseline) for v in prior)
            threshold=max(min_delta,z_threshold*1.4826*mad)
            flagged=abs(slot["value"]-baseline)>threshold
            result.update(anomaly=flagged,baseline=baseline,mad=mad,threshold=threshold,score_state="scored")
            if not flagged:prior.append(slot["value"])
        if len(prior)>lookback:del prior[:-lookback]
        results.append(result)
    return results
