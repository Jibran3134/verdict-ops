NATURAL PROPOSAL EXPANSION v4 -- CURATION POOL, NOT TRAINING DATA

162 source-authored candidates: 126 public GitHub problem/feature requests from
42 topic families, plus 36 existing YC company concepts sampled from nine tags.
The 972 six-dimension tasks are UNLABELED, not 972 abstentions or approved labels.
Proposed pool split: 678 train / 144 validation / 150 final-test tasks, grouped by
connected source/repository families before annotation. These are prospective
assignments; the pool has not been used to train, select or evaluate a model.

Open artifacts/Natural-Proposals-v4-Curation.xlsx: Start here, Proposals, Case
design, Annotation tasks and Evidence. Source wording is preserved separately
from the student adaptation. Do not present existing companies as novel student
inventions or historical success labels. Some issues are bugs/problem hypotheses,
not feature requests or standalone product proposals. Shortlisting is AI work,
not human semantic verification. A few short but concrete requests are retained.

The 289 selected source records are YC (unofficial yc-oss mirror), GitHub and
Stack Exchange. Related repositories, YC matches and Q&A search hits are CANDIDATE
context only; they are not proven direct competitors or supporting unmet needs.
Read the actual relevant text before assigning any label. Quotes are exact
bounded chunks of the saved sanitized source; full saved request text is capped
at 1,800 characters and may omit later detail. Follow original URLs as needed.
Dates/state/reuse terms and source attribution remain available in the register.
Open is not proof of unmet need; closed/answered is not proof of resolution.
Repository licenses do not automatically license user issue text.

WHY v3 IS NOT FROZEN
The source-only title-suffix lookup reproduces 115/144 (79.86%) of v3's final-test
labels, including 100% competition and differentiation. All 144 v3 abstentions
share its thin-proposal scenario. The user reports manually reviewing v3; the
corpus-design problem persists independently of that review. v3 and all older
artifacts are preserved byte-for-byte. This expansion does NOT inherit their
manual review, and its current absence of labels does NOT prove improved
generalization or a balanced score distribution.

BEFORE FINAL TRAINING FREEZE
1. Reject unsuitable candidates; write a bounded student implementation and real
   or explicitly stipulated profile, effort and data/deployment conditions.
2. Curate dimension-specific relevant evidence. Assign scores and reasons from
   the locked rubrics; do not manufacture high scores to fill bins. Include
   selective abstentions in detailed proposals when only one dimension lacks
   evidence, and genuine score contrasts that do not depend on wording alone.
3. Recompute grouping globally if mixing old/new pools. New-only assignments do
   not make concatenation with v3 safe: overlapping entities/sources must move
   together. Retain final-test independence from fitting and model selection.
4. Record actual annotations and independent final-test review. New profiles and
   labels require fresh review; do not convert blank fields to approval flags.
5. Re-audit evidence, consistency, low/middle/high coverage and selective
   abstention. Run title/style shortcuts and tokenizer checks on the FINAL
   labeled version, then freeze hashes and package it for one planned GPU run.

No new label accuracy, calibration, GPU training, model improvement or
training-readiness is claimed. The normal training/export loader rejects this
unlabeled pool. It cannot be used as reviewed JSONL without explicit conversion.

REPRODUCE (fresh output paths; requires network only for collection/supplement)
python -m jobs.finetune.proposal_collect
python -m jobs.finetune.proposal_yc
python -m jobs.finetune.proposal_pack
python -m scripts.proposal_handoff
python -m jobs.finetune.proposal_audit data/training/scorer-balanced-v3/annotations.jsonl
