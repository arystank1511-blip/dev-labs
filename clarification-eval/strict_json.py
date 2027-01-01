"""Reject ambiguous JSON objects and non-standard numeric literals at input boundaries."""
import json


def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key]=value
    return result


def _nonfinite(value):
    raise ValueError(f"non-finite JSON constant: {value}")


def loads(text):
    return json.loads(text,object_pairs_hook=_unique,parse_constant=_nonfinite)
