# Annotating the scorer dataset

Open http://localhost:8088, sign in, and choose **Annotation lab**. The application still uses its computed baseline; labeling alone does not activate a trained model.

## First pilot

1. Create a **12-case pilot**. Leave **Practice only** unchecked for your real project work. Practice batches are for learning the interface and cannot enter training exports.
2. Open a case. Its project proposal and student constraints are explicitly AI-authored drafts, not claims about a real student. Refine the scope, required skills, estimated build effort and hypothetical profile. Weekly hours already cover the entire team.
3. Read the supplied excerpts and original source links. Keep relevant excerpts; use **Find supporting evidence** to add actual stored KB excerpts, up to six. Each supplied excerpt is limited to 450 characters to match the scorer input. Opening a source does not automatically add its other content to the model context.
4. Confirm the context. Then choose a score or explicitly abstain for each dimension. Enter confidence and select supporting citation IDs for every numeric score. Explain the decision in at least 20 characters. Labels begin blank; there are no prefilled scores.
5. Click **Save labels**. You can save completed dimensions before finishing the whole case. A complete case has all six dimension labels. Saved work survives reloads; unsaved edits are identified and navigation prompts before discarding them.

All dimensions use 0–5 with higher scores more favorable. In particular, a high risk score means lower residual risk. Use zero when the supplied context supports the lowest rubric anchor; use abstention when the facts needed to judge are missing. Unknown effort requires feasibility abstention. A missing fact is not evidence of safety or differentiation.

## Work with your teammate

Your teammate first registers an account in the same application. Add their exact registered email under **Your review team**. This grants batch access; it does not send an external email.

Training cases become exportable when all six labels are saved. Evaluation cases need all six labels and an independent check from the other account. The author cannot approve their own evaluation labels. The reviewer checks the context, evidence, rubric, scores, citations and explanations, records review notes, and selects **Approve evaluation review**.

If the reviewer changes labels before approving, save the revisions first. The saver becomes the label author, and the other teammate must check the revised evaluation case. Approved cases are locked. **Reopen and clear labels** permits a context revision, clears all six labels and prior approval, and retains their previous state in the database audit history. The current export excludes that case until it is completed again.

Discuss disagreements on the pilot before expanding. Counts cannot establish label quality. Check score coverage, abstention rates, source relevance and whether explanations actually follow the chosen anchor. Metadata-only product cards often cannot support strong market or risk claims.

## Reach the minimum counts

One complete idea/profile case produces **six examples**, one per dimension.

| Set | Minimum | Equivalent complete cases |
| --- | --- | --- |
| Training | 300 rows | 50 training cases |
| Independently checked evaluation | 60 rows | 10 evaluation cases |

The pilot has nine training cases and three evaluation cases. **Add remaining 68 cases** expands to 80 cases: 68 training cases (408 potential rows) and 12 evaluation cases (72 potential rows). All four profile variants of an idea family stay on the same side of the split. The bank contains 20 families; its source excerpts come from the packaged 1,545-card public snapshot.

Split the annotation work between both students and cross-check evaluation cases. Do not mark AI drafts or automated test labels as human-reviewed data. Practice labels contribute zero training rows and zero qualifying evaluation rows.

## Export and train later

**Download current labels** exports complete training cases and approved evaluation cases, even before the minimum counts are met. The file is a partial dataset at that point. **Download training dataset** enables after at least 300 training rows and 60 independently reviewed evaluation rows are available. Both buttons require saved edits.

Each JSONL row includes its idea family, fixed split, full project/profile context, frozen evidence, selected citations, reason, confidence, annotator ID, reviewer ID where applicable, timestamps and context/source fingerprints. `human_checked` identifies peer-checked evaluation rows; training labels have their author identity but do not set that flag. The training loader rejects duplicate idea/dimension rows, cross-split families, outside citations, practice rows and insufficient counts. Its system/user prompts now share the inference builder, including rubric anchors and computed context features.

Keep scoring evaluation ideas and families separate from the human verdict tuning/test set. An idea-family split protects profile variants; it does not prove that every related topic or source excerpt is independent. Audit semantic overlap and label/score coverage before reporting model accuracy.

Save exports under ignored `data/runtime/` for local training preparation. The legacy `jobs.finetune.prepare` command remains an unlabeled-task generator; older draft files with short evidence metadata need curation/conversion rather than being treated as completed training data. GPU training, token-budget checks, model comparison and activation are separate steps in [the fine-tuning workflow](../jobs/finetune/README.md).

Personal labels and audit history live in the application database. Share access through the batch rather than committing those records or private exports to Git. The committed `annotation-cases.json.gz` contains only unlabeled proposals, synthetic profile scenarios and public source excerpts. Rebuild it to a new output path with `python -m jobs.finetune.review_batch --output <new-path.json.gz>`; the generator refuses to overwrite an existing file.
