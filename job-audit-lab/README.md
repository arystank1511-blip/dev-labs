# Job Audit Lab

A dependency-free offline demonstration of scheduled-job observability.
It generates expected local wall-clock slots with DST handling, validates
recorded attempts, reconciles coverage with an observation cutoff and grace
period, and separately audits recorded effect receipts and due manifests. Delay reports
separate queue wait, actual execution, and observation lag.
There is no scheduler, real production data, notification, or network call.

Run from the repository root:

```sh
python -m unittest discover -s job-audit-lab -v
python job-audit-lab/demo.py /tmp/job-audit-new
```

Open the generated `report.html`. The output directory must be new.
The eight fictional slots produce four successes, one missing, one queued,
one pending and one future. Among successful slots, one has an explicit zero
due count; another has an unknown due count; a third has duplicate recorded
effect receipts; the late one has a failed effect receipt. The missing slot
has a known due effect without a recorded success receipt.

A run's success is not proof of delivery. Receipt records are not
independently verified effects. An absent attempt could reflect missing logs
or another scheduler. A delayed record does not leak into an earlier
observation cutoff. DST gaps are explicitly excluded and repeated wall-clock
times produce two distinct UTC slots, a documented simulation convention,
not a claim about any actual cron provider.
