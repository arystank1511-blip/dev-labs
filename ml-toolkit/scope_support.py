"""Compose provenance-aware scope resolution and the static support policy.

The caller supplies an intent family and candidate IDs; this layer neither
classifies intent nor authenticates device observations. Never executes actions.
"""
from scope_provenance import resolve
from scope_text_hints import extract
from support_policy import decide


def recommend(corpus, actions, ticket):
    observations = ticket.get("observations")
    if not isinstance(observations,list) or any(not isinstance(r,dict) or r.get("source")=="text" for r in observations):
        raise ValueError("provide structured observed/confirmed values only")
    hints = extract(ticket["text"])
    scope = resolve(observations + hints)
    if not scope["ready"]:
        # Validate original catalog and ranked IDs even when scope is missing.
        decide(corpus,actions,[dict(id=ticket["id"],family=ticket["family"],ranked=ticket["ranked"],
                                    platform=None,version=None)])
        return dict(id=ticket["id"],decision="clarify",action=None,executed=False,
                    question_fields=scope["conflicts"]+scope["missing"],scope=scope,evidence={})
    result = decide(corpus,actions,[dict(id=ticket["id"],family=ticket["family"],ranked=ticket["ranked"],**scope["values"])])[0]
    return dict(result,question_fields=[],scope=scope)
