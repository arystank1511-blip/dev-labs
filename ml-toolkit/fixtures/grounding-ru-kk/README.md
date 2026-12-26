# Fictional grounding controls

All notices are invented classroom examples, not actual route or course
information. Queries cover two translations of a forward/reverse route,
two multi-part course questions and two price questions with no evidence.
Each direction is kept in the same source family as its translations and
price query. Train/validation policies must not split those families.

Only same-language documents are labeled relevant in this fixture; identical
facts in the other language are not evaluated as relevant here. For direction
questions the notice is relevant either way: it supports the forward trip and
explicitly contradicts the reverse positive claim. A retrieved document is
not by itself evidence of a positive answer. The invented course has six
workshops and three projects, kept in separate passages. Price is unknown.
The route mapping is manually annotated structured evidence, not NLP output.

Do not treat these eight designed controls as a representative held-out
test set or actual transport information. No model is trained on them.
