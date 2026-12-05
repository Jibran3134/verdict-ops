YC / GitHub / Stack Exchange pilot -- 10 cases, 60 AI draft scoring rows

Start with artifacts/YC-Pilot-Review.xlsx. Its Case index links to the ten
ideas, each hypothetical student profile, source excerpts and six draft scores.
Use the Review export sheet to record edits, then export that sheet as UTF-8 CSV.
Edits to case pages are reading notes only; they do not update annotations.

48 rows are assigned to training and 12 to evaluation, with different company
families. This is a small review pilot, not a complete training dataset. It has
zero human checks and zero confirmed contexts. It cannot satisfy the required
300 training examples or 60 checked evaluation rows. Do not train it as-is.

Demand, feasibility and learning have tentative numeric AI labels. Competition,
differentiation and risk abstain: the excerpts do not establish market coverage,
a unique unmet gap or a safety assessment. Those abstentions are not zero scores.
Read original sources before confirming or changing labels. Add evidence rather
than assigning unsupported high scores. Profiles/scopes/effort are hypothetical.

Sources come from the public YC directory via the unofficial yc-oss JSON mirror,
official GitHub API and official Stack Exchange API. Only short sanitized excerpts
and selected metadata are saved; authors' account records and complete API replies
are discarded. sources.jsonl records original links, transport URLs, content hashes,
licenses/attribution and mirror provenance. Collection time may reflect a cached
M5 response up to six hours old. Public access alone is not a blanket right to
redistribute or train on the content: review upstream usage requirements.

YC and the corresponding company GitHub share a company key; do not count them as
independent demand evidence. Multiple Stack Exchange questions may also be related
or from the same author. Human reviewers must inspect independence and relevance.
Historical questions can explain a difficulty without showing it remains unmet.

Apply actual reviews to a NEW path:
  python -m jobs.finetune.apply_reviews data/training/yc-pilot-v1/annotations.jsonl YOUR-REVIEW.csv --output data/runtime/yc-pilot-reviewed.jsonl
Review flags and identities must represent real work. At least 60 independently
checked evaluation rows will require expanding the bank beyond this pilot.
The normal training exporter intentionally rejects an unchanged pilot.

Reproduce collection in a fresh directory (network required):
  python -m jobs.finetune.pilot collect --output data/runtime/new-yc-pilot
Compile the saved sources without network:
  python -m jobs.finetune.pilot compile --output data/runtime/new-yc-pilot
Install requirements-data.txt to rebuild the workbook at a NEW destination:
  python -m scripts.readable_dataset --data data/runtime/new-yc-pilot --output artifacts/New-YC-Pilot.xlsx

The old scorer-v2 bank and its Hacker News evidence are preserved separately.
Do not combine banks without checking family/source overlap and dataset provenance.
