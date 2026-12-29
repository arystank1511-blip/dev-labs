"""Resolve explicit support scope without turning an inference into a fact.

Only server-observed or explicitly user-confirmed values are trusted. Text
observations are hints: they can raise a conflict but never establish scope.
The caller is responsible for authenticating the source of each observation;
the string label here is not an authorization or security boundary.
"""
from support_policy import platform, version


def resolve(observations):
    if not isinstance(observations, list):
        raise ValueError("observations must be a list")
    fields = {"platform": [], "version": []}
    for row in observations:
        if not isinstance(row, dict) or set(row) != {"field", "source", "value"}:
            raise ValueError("invalid observation")
        field, source, value = row["field"], row["source"], row["value"]
        if field not in fields or source not in ("observed", "confirmed", "text"):
            raise ValueError("unknown field/source")
        value = platform(value) if field == "platform" else version(value)
        if value is None:
            raise ValueError("missing values must be omitted")
        fields[field].append((source, value))
    values, conflicts, missing = {}, [], []
    for field, items in fields.items():
        trusted = {v for s, v in items if s != "text"}
        all_values = {v for _, v in items}
        if len(all_values) > 1:
            conflicts.append(field)
        elif len(trusted) == 1:
            values[field] = next(iter(trusted))
        else:
            missing.append(field)
    return dict(values=values, conflicts=conflicts, missing=missing,
                ready=not conflicts and not missing)
