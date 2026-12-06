# Locked v1 rubrics and worked examples

Each of the six JSON files contains score anchors 0-5 and one concrete worked
teaching example per level. Examples state hypothetical conditions, the expected
score and its justification. They are AI-authored documentation, not collected
observations, human labels, training rows or measured model outputs.

Closed-inventory examples establish only their explicitly bounded exercise.
They never establish public competitor absence, market demand or universal safety.
No fabricated public evidence IDs are attached to the examples. Actual scorer
responses still require citations to real supplied evidence.

The v1 anchors, their meaning and the reviewed dataset remain unchanged.
`app/scoring_context.py` uses only the anchors in the inference rubric text;
these documentation examples do not alter the locked adapter prompt.
