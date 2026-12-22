# ML Toolkit

Dependency-free offline utilities for inspecting synthetic or otherwise
authorized evaluation datasets. Each module has its own CLI and focused unit
tests; run all tests with `cd ml-toolkit && python -m unittest discover -v`.

## Split leakage audit

```text
id,split,text
a,train,Example
b,test,example
c,test,Another sample
```

Save this as a CSV and run `python split_audit.py dataset.csv`. It reports
normalized duplicate groups across splits using NFKC, case folding and
whitespace folding, without printing raw texts. Exit 1 means candidate leaks,
2 invalid data. This misses paraphrases and may over-group cases where case
or formatting matters; inspect the flagged IDs before removing data.

Additional tools document their input and limitations in their module
docstrings; use `python <module>.py --help` for usage.
