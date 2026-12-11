"""Assemble a bounded, evidence-based deadline hand-in without modifying development files."""
import hashlib
import json
import re
import shutil
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts/Submission-2026-12-06'
OUT.mkdir(exist_ok=True)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodySubmission', fontSize=10, leading=14, spaceAfter=9))
styles.add(ParagraphStyle(name='SmallSubmission', fontSize=8, leading=10.5, spaceAfter=7))
styles.add(ParagraphStyle(name='CellSubmission', fontSize=8, leading=11))

def p(s, style='BodySubmission'):
    return Paragraph(escape(str(s)), styles[style])

def footer(c, d):
    c.setFont('Helvetica', 8)
    c.drawString(36, 22, 'VerdictOps | Submission snapshot | 6 December 2026 | Asia/Karachi')
    c.drawRightString(d.pagesize[0]-36, 22, str(d.page))

def table(headers, rows):
    t = Table([[p(x, 'CellSubmission') for x in row] for row in [headers, *rows]], repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e0e7ff')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#cbd5e1')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
    return t

pages = []
def page(title, paragraphs, headers=None, rows=None, after=None, refs=''):
    pages.append(dict(title=title, paragraphs=paragraphs, headers=headers, rows=rows, after=after or [], references=refs))

page('1. Project summary and submission scope', [
    'VerdictOps helps students discover and validate project ideas using their goals, available time and constraints, a public-source knowledge base, evidence-backed dimension scores and a deterministic verdict engine. It implements the assignment M1-M14 roles with independent service endpoints and containers, persisted workflows, a React interface and operational controls.',
    'The interface supports registration and saved profiles, Discover and Validate, streaming progress, budget approvals, evidence views, challenge, history, comparison and a versioned what-if. A real baseline Kubernetes release and nightly ingestion have succeeded. The fine-tuned scorer has been trained and measured; a merged model has passed standalone and gateway integration checks.',
    'This is a deadline snapshot, not a claim that every requirement has been completed. The strongest outstanding gaps are separate human verdict calibration and before/after confusion matrices, final Kubernetes model activation and full trained-mode browser acceptance, and complete academic collaboration evidence. Existing historical screenshots are explicitly distinguished from current model measurements.',
    'Submission repository: https://github.com/Jibran3134/verdict-ops. It is private; access for the instructor must be confirmed by the students. The report follows Project (1).pdf and Project_Guide.pdf. Report pages are separate from the screenshot appendix. No minimum scorer accuracy percentage is specified by those documents.',
    'Names: Muhammad Jibran (Jibran3134) and Alishba Nasir (AlishbaNasir-eng). Students must verify their full registered names, enter roll numbers and sign the supplied contribution sheet. AI-assisted implementation and analysis are disclosed in the included AI log.'
], refs='Project (1).pdf; Project_Guide.pdf; docs/validation/; docs/scorer-training-run.md')

page('2. Architecture, modules and workflow', [
    'M1 UI/API -> M2 profiles and persistence -> M3 resumable orchestration. M3 coordinates M4 scouts through M5 tools, M6 retrieval/M6i ingestion, M7 trend analysis, M8 ideation, M9 score coordination/M10 dimension scorer and M12 critic. M11 alone computes verdicts. M13 records AgenticOps evidence; M14 provides CI/CD and platform delivery.',
    'PostgreSQL persists production sessions, ideas, versions and checkpoints; Redis supports caching. Local SQLite and lexical vectors provide a portable development path. Services share Python libraries but have distinct deployment identities, Dockerfiles and role endpoints. M5 is the controlled public HTTP/model gateway.',
    'Discover retrieves question/complaint evidence separately from product metadata. When necessary it makes one bounded topic-specific Stack Exchange search. The model proposes at most three candidates, a skeptic raises objections and the critic checks cited excerpts. One bounded resolution round retains or drops proposals; surviving ideas enter ordinary validation.',
    'Validate retrieves evidence, runs four scoring groups covering six dimensions, checks claims and applies deterministic gates. Failures, budget pauses and approvals retain checkpoints. What-if creates version 2 rather than overwriting version 1; history and comparison preserve the earlier decision.',
    'Schema guards reject unknown dimensions, unsupported citation IDs and invalid score objects. Retries and local-to-hosted fallback are bounded and logged. Busy model admission fails quickly; nested HTTP/RPC limits account for slow CPU inference. Identical keep copies are accepted in debate resolution; changed proposals and unsupported drops remain constrained.',
    'Real integration: Validate completed in 367.98 seconds with INSUFFICIENT_EVIDENCE and all six initial scores abstaining. A changed effort estimate produced version 2. An originally failed Discover run was resumed after a citation/keep correction and completed with three provisional ideas. This is scoped API/engine evidence, not a fresh full trained-mode browser acceptance.'
], refs='app/orchestrator.py; app/discovery.py; app/verdict.py; services/; artifacts/app-integration-followup-v1/acceptance.json')

page('3. Verdict rules, rubrics and calibration', [
    'Six 0-5 dimensions are demand/pain, competition, differentiation, feasibility, risk and learning. Higher is better: a high competition score means a more favorable competitive situation, and a high risk score means lower or better-managed risk. Rubric JSON files define anchors; unknown scores remain null rather than invented values.',
    'Hard gates require at least three independent sources across two platforms, effort within available team hours, acceptable risk and no equivalent existing product unless differentiation is at least 3. Incomplete assessments yield INSUFFICIENT_EVIDENCE. Assessed effort/risk/clone failures can yield NO-GO.',
    'Weighted total = sum(weight x score)/5. Starting GO threshold is 70, NO-GO threshold 50, score floor 1.5 on the first five dimensions and minimum confidence 0.5. Confidence = 0.7 x mean dimension confidence + 0.3 x min(1, independent sources/5). These remain initial rules rather than empirically tuned parameters.'
], ['Goal','Demand','Comp.','Differ.','Feasib.','Risk','Learn.'], [
    ['Startup',25,20,20,15,15,5],['Portfolio',15,15,15,25,10,20],['Course',10,10,15,35,10,20]
], [
    'Worked rule illustration, not a measured model case: portfolio scores [3.5, 2, 3, 4, 3.5, 4.5] give 70.5 if all gates pass. Reducing feasibility weight from 25 to 20 and redistributing proportionally gives about 69.9, flipping the threshold result. Weight sensitivity +/-20% and least-confident score +/-1 expose borderline recommendations.',
    'Accepted challenges reduce the affected score by 0.5 with a total cap of 1, and reduce confidence by 0.1. A real source-excerpt challenge was defended. Hypothetical what-if targets are kept distinct from observed model outputs.',
    'Required verdict calibration is unfinished: eval/verdict_labels.json is empty. There are no genuine before/after confusion matrices or measured false-GO counts. These cannot be inferred from dimension-score accuracy. Separate human verdict cases, tuning/test separation and justified final rules remain necessary.'
], refs='config/verdict.json; app/verdict.py; rubrics/; eval/verdict_labels.json; tests/test_verdict.py')

page('4. Knowledge base and reviewed retrieval', [
    'The reproducible knowledge-base snapshot contains 1,545 cards: Hacker News 153, GitHub 692 and Stack Exchange 700. Original URLs, stable card/chunk IDs and bounded source excerpts are preserved. Collection applies API pacing, robots checks, sanitization and retries/backoff. Counts refer to this snapshot; subsequent nightly ingestion can change the live KB.',
    'The later scorer dataset uses the student-selected YC, GitHub and Stack Exchange sources. YC transport is the explicitly unofficial yc-oss public JSON mirror, with original YC URLs retained. This training-source decision does not rewrite the older runtime KB source composition.',
    'Retrieval combines lexical/vector signals with reranking and filters by source, date and niche. The deployed image supports local BGE ONNX semantic embeddings. Portable lexical evaluation and semantic deployment evaluation must be reported separately.',
    'The students completed the retrieval workbook and confirmed it. All 20 actual student query entries and relevance decisions were imported without inventing authorship dates. The imported benchmark was evaluated locally; original AI-draft query and baseline files are preserved.'
], ['Benchmark / mode','Queries','Recall@5','MRR','Scope'], [
    ['Student-reviewed / lexical','20','0.85 (17/20)','0.5508','Current local measurement'],
    ['Earlier AI draft / lexical','20','0.90','0.7375','Historical; different queries'],
    ['Earlier AI draft / semantic','20','0.95','0.90','Historical; different queries']
], [
    'The new lexical CI floor was set locally to 0.85 based on the reviewed benchmark. Semantic remeasurement and publishing this local handoff are pending. The old semantic result is not a measurement on the new handwritten queries. Twenty queries remain a small, developer-topic-heavy benchmark.',
    'Product metadata, related repositories and questions are candidate context rather than proof of demand or competitor absence. Exact citation membership does not establish entailment; independent-source counting cannot fully resolve syndicated or related entities.'
], refs='artifacts/Retrieval-Queries-Review.xlsx; artifacts/retrieval-review-acceptance.json; artifacts/retrieval-reviewed-evaluation.json; eval/retrieval_queries.json; docs/validation/semantic-evaluation.json')

page('5. Final scorer data and executed fine-tuning', [
    'Reviewed natural v4 contains 972 dimension tasks for 162 ideas: 672 train, 156 validation and 144 final test. Splits isolate idea/source/entity families. The students confirmed reviewing the labels and both checking final-test cases. This user attestation is the review provenance; original AI labeling is disclosed and dates are not invented.',
    'Real source wording is separated from explicit hypothetical proposal scope, student profiles, resources and safeguards. The corpus covers all six dimensions and score levels in training, but per-dimension gaps and concentrated classes remain limitations. Blank labels in older unlabeled pools are not abstentions; older shortcut-prone banks are preserved separately.',
    'A real QLoRA run completed on a Colab Tesla T4 with Qwen/Qwen2.5-1.5B-Instruct. Frozen final-test tasks never entered fitting or validation loss. The same reviewed data were retained throughout the validation investigations.'
], ['Executed setting','Value'], [
    ['Training / selection','2 epochs; 168 optimizer steps; lowest validation loss checkpoint'],
    ['QLoRA / LoRA','NF4 double quantization; FP16; r16 / alpha32 / dropout0.05; q/k/v/o'],
    ['Optimization','LR 0.0002; batch1; accumulation8; seed42'],
    ['Context / evaluation','2560 tokens; dynamic padding; validation batch1; loss only'],
    ['Losses','Mean train 0.393163; best validation 0.122317'],
    ['Time / memory','1741.62 s trainer/save; peak allocated GPU 6,767,127,552 bytes']
], [
    'The first GPU attempt failed during batch-8 validation after one epoch and did not save weights. The successful attempt used batch-1 validation. Training environment: Torch 2.14.1+cu130, Transformers 5.24.1, PEFT 0.22 and bitsandbytes 0.50.2. Training-base revision was not recorded; the restored validation/merge base was pinned later, a reproducibility limitation.',
    'Reviewed annotations SHA-256: b81c9da34c272a669135849ee1ddd1c4ce902f17b34d76ffad2adb4e8c1c948b. Adapter SHA-256: b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5. Weights are deliberately outside Git and this submission ZIP.'
], refs='data/training/scorer-natural-v4-reviewed/; docs/scorer-training-run.md; artifacts/scorer-natural-v4-evaluation/training/')

metrics = json.loads((ROOT/'artifacts/scorer-natural-v4-evaluation/comparison.json').read_text())
page('6. Frozen base / fine-tuned / hosted comparison', [
    'The same fixed 60 hand-checked final-test tasks, ten per dimension, were attempted for all three models: 50 numeric references and 10 abstentions. Reference answers were removed from prompts. No checkpoint was selected on test results, and no test response was repaired to improve the reported score.',
    'Base and adapter use Qwen2.5-1.5B-Instruct with greedy NF4 inference and a 512-new-token budget. Hosted comparison uses Groq openai/gpt-oss-20b, temperature0, low reasoning, JSON-object mode and a 1500-completion-token budget. Provider execution differences limit the comparison.'
], ['Metric','Base Qwen','Fine-tuned Qwen','Groq GPT-OSS-20B'], [
    ['Schema/task valid','0/60','59/60','0/60'],
    ['Parseable JSON','0/60','59/60','59/60'],
    ['Numeric coverage','0/50','23/50 (46%)','0/50'],
    ['Within 1 / all numeric refs','0/50','17/50 (34%)','0/50'],
    ['MAE / valid numeric','Unavailable','0.8261 on 23','Unavailable'],
    ['Expected abstentions correct','0/10','9/10','0/10'],
    ['Evidence ID membership','Unavailable','100% emitted IDs','Unavailable'],
    ['Mean measured latency','7.886 s','7.845 s','1.024 s (59 calls)'],
    ['Mean API-price equivalent','$0 hosted calls','$0 hosted calls','$0.00025053']
], [
    'Within-one uses all 50 numeric references, counting invalid outputs and unexpected abstentions as misses. MAE is conditional on covered numeric cases, so 0.8261 does not represent all-task accuracy. Evidence membership checks IDs, not semantic truth. GPU costs were not measured. Groq cost is a token-price equivalent, not an invoice; one HTTP400 was retained and successful calls excluded rate-limit waiting from latency.',
    'Fine-tuning improved format adherence but over-abstained: 35 null outputs, including 26 numeric-reference cases. A train-only modal-score baseline reached 31/50 within-one (62%). Failure example request-2414379f46690889:competition has reference2; the adapter abstained despite category alternatives. Base included2 but invalid fields, so neither produced a valid correct numeric result.',
    'This is the frozen final-test comparison. It does not establish a general reasoning ranking of the base and hosted models, which failed this strict prompt/schema contract.'
], refs='artifacts/scorer-natural-v4-evaluation/comparison.json; failure-cases.json; numeric-baseline.json; eval/scorer-comparison-v4.json')

page('7. Validation diagnosis and model serving', [
    'Subsequent investigations used 36 validation tasks only (33 numeric, 3 null), with unchanged weights/data. A clarified prompt worsened coverage and was rejected. Inherited repetition penalty1.1 favored abstention; setting it explicitly to1.0 improved numeric coverage without further training.'
], ['Validation-only metric','Penalty1.1','Penalty1.0'], [
    ['Numeric coverage','17/33','30/33'],
    ['Within-one / numeric references','13/33 (39.4%)','20/33 (60.6%)'],
    ['Unexpected abstentions','16','3'],
    ['Correct required abstentions','3/3','1/3'],
    ['Numeric MAE / covered cases','1.1176 on17','1.4333 on30']
], [
    'The increase trades fewer unnecessary abstentions for two false numeric answers on required abstentions. MAEs cover different subsets; paired common cases do not show an error reduction. The simple modal baseline also reaches20/33. The 60.6% figure is validation within-one agreement, not exact accuracy or a replacement final-test result.',
    'The adapter was merged with a pinned restored base into a serving archive, with all eight artifact hashes verified. Greedy generation explicitly uses repetition penalty1.0. The archive SHA-256 is 561a9560c2fff7ffc362ef64cf9b822a84332474752ce9b3153eaa3a043f7c19. No weight fitting occurred during merge.',
    'Standalone CPU serving passed /health, /ready, direct /score and M10->M5->runtime checks. A valid abstention took about41.5 seconds. FP16 was too slow on this AVX2 CPU; FP32 used about6.1GiB under an8GiB/4CPU envelope. One successful smoke is not broad numeric quality acceptance.',
    'A hash-verified offline PVC importer, import Job, model Service, probes, policies and rollout/rollback integration are implemented. Both runtime and weight images were built and pushed to the local registry after a large-blob timeout/retry. The exact runtime image passed its fixable-critical vulnerability gate. PVC import, live Kubernetes model activation and final browser acceptance remain unfinished at this snapshot.'
], refs='artifacts/scorer-neutral-generation-v1/; artifacts/scorer-serving-v2/; services/model-runtime/; k8s/model-runtime.yaml; scripts/model_runtime.py')

page('8. AgenticOps, CI/CD and deployment evidence', [
    'Traces record run IDs, role/tool/model events, tokens, cost, latency, retry, caching, errors and decisions. Budgets reserve capacity before work and persist waiting-approval state. Known rejected local/provider calls refund reservations; uncertain charges remain conservative. Dashboard/drift outputs describe coverage, freshness and verdict-distribution changes rather than model accuracy.',
    'Behavioral evidence covers malformed JSON, unknown citations, malicious/empty source content, tool timeouts, replay, approvals and version persistence. Historical browser captures show profile, Discover, insufficient evidence, challenge, history, what-if version2, budget pause and mobile layouts. Annotation screenshots show excluded practice data, not the final training review.',
    'GitHub Actions requires backend, frontend and containers checks on protected main. Small feature PRs and check-gated automatic merging are used; strict freshness and conversation resolution remain enabled. Main CI run47677908882 passed for merged platform change53c3f080305995813e13f85d544b2eba8b97a568. This is a verified checkpoint, not a claim about every later commit.',
    'At the user\'s request GitHub review approval is not a merge gate. This differs from the guide\'s teammate-review gate; actual teammate reviews and a deliberate conflict demonstration remain academic evidence requirements. Saved credentials and assigned ownership never authorize fabricated reviews or signatures.',
    'Jenkins was restored with a separate agent and now tracks main. Build10 passed verification. Delivery13 passed tests, image build/scan, registry push, rollout and smoke; nightly15 completed ingestion and live-KB evaluation. Earlier delivery11 failed Kubernetes preflight before application changes. Five new actual Chrome screenshots include these observed states.',
    'Kubernetes uses separate module workloads, pinned multi-stage/non-root images, probes, resource requests/limits, ConfigMaps/Secrets, PostgreSQL/trace PVCs, gateway HPA and default-deny policies with public egress through M5. A historical controlled bad-image rollout retained a prior replica and rollback restored it; saved isolation checks blocked M11 external traffic and allowed M5. These receipts precede the unfinished model activation.',
    'Historical measured resources include KB407Mi, orchestrator68Mi, PostgreSQL106Mi and three gateway replicas64-75Mi each. Measurements are workload-specific, not load-test capacity guarantees. Model CPU resources are based on the separate6.1GiB serving measurement. No new stress test is claimed.'
], refs='docs/validation/; docs/validation/resources.txt; artifacts/jenkins-main-restoration/; docs/screenshots/submission/20261206-224507/; .github/workflows/; Jenkinsfile; k8s/')

page('9. Requirement status, limitations and hand-in', [
    'Completed evidence includes modular application and UI, public KB above1500cards/three sources, 20 student-written retrieval queries with local metrics, reviewed scorer data above300training/60checked-test examples, executed1.5B QLoRA, fixed three-model test comparison, merged serving artifacts, baseline container/Kubernetes delivery, green and failed Jenkins evidence, AgenticOps receipts, four ADRs and an AI log.',
    'The scorer remains experimental: over-abstention, limited numeric agreement, weak class coverage, hypothetical contexts and a small benchmark limit generalization. Citation membership is weaker than semantic correctness. Training-base revision provenance is incomplete. Frozen test and later validation numbers are kept separate.',
    'Unfinished assignment work: separate human verdict labels, tuning and before/after confusion matrices with unsafe-GO counts; concrete worked rubric cases where missing; final model PVC import/activation and full trained-mode UI acceptance; reviewed-query semantic remeasurement; real teammate review/conflict evidence and any missing required platform/Actions screenshots. Existing receipts do not substitute for absent screenshots.',
    'Private repository access and academic identity fields cannot be verified by this package. Both students must enter genuine roll numbers, verify the contribution entries against their actual work/history and sign. No signature, review or contribution count has been invented.',
    'Deadline packaging deliberately pauses development and GitHub publishing. The reviewed retrieval handoff and new documentation/screenshots are included locally and may not yet be present on remote main. The ZIP is documentation/evidence, not a self-contained deployment or model-weight distribution.',
    'Included hand-in: this nine-section report; a separately captioned screenshot appendix; AI-usage log; four decision records; contribution sheet for real completion/signature; repository link/checklist; selected measured JSON evidence and human-reviewed retrieval export. Retained raw screenshots are included for legible inspection. The students should submit this honest snapshot and identify unfinished requirements rather than claim full completion.'
], refs='Project (1).pdf submission requirements; Project_Guide.pdf sections6,10,11; docs/contributions.md; docs/decisions/; package README.txt')

story=[]
for i, item in enumerate(pages):
    if i: story.append(PageBreak())
    else:
        story += [p('VerdictOps', 'Title'), p('CS4032 Software Construction and Development', 'Heading2'), p('Deadline submission snapshot - 6 December 2026', 'SmallSubmission')]
    story.append(p(item['title'], 'Heading1'))
    story += [p(x) for x in item['paragraphs']]
    if item['headers']: story += [table(item['headers'],item['rows']),Spacer(1,10)]
    story += [p(x) for x in item['after']]
    story.append(p('Evidence: '+item['references'], 'SmallSubmission'))
SimpleDocTemplate(str(OUT/'Project-Report.pdf'),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=30,bottomMargin=36,title='VerdictOps - project report',author='Muhammad Jibran and Alishba Nasir; AI-assisted submission draft').build(story,onFirstPage=footer,onLaterPages=footer)
(OUT/'report-source.json').write_text(json.dumps(pages,indent=2),encoding='utf-8')

shots=[]
index=(ROOT/'docs/screenshots/README.md').read_text(encoding='utf-8')
for filename, caption in re.findall(r'\| \[[^\]]+\]\(([^)]+\.png)\) \| (.*?) \|',index):
    path=ROOT/'docs/screenshots'/filename
    if path.is_file(): shots.append((path,caption,'Historical baseline browser evidence. Annotation captures use excluded practice data.'))
capture=ROOT/'docs/screenshots/submission/20261206-224507'
manifest=json.loads((capture/'manifest.json').read_text())
for item in manifest['screenshots']:
    shots.append((capture/item['file'],item['caption'],'Actual Chrome capture: '+manifest['captured_at_Asia_Karachi']+' | '+item['url']))
appendix=[]
raw=OUT/'screenshots'
raw.mkdir(exist_ok=True)
captions=[]
for i,(path,caption,scope) in enumerate(shots,1):
    if i>1: appendix.append(PageBreak())
    im=Image(str(path)); im._restrictSize(760,405)
    appendix += [p(f'{i}. {caption}','Heading2'),p(scope,'SmallSubmission'),Spacer(1,8),im]
    filename=f'{i:02d}-{path.name}'
    shutil.copy2(path,raw/filename)
    captions.append(f'{filename}: {caption}\n{scope}')
SimpleDocTemplate(str(OUT/'Screenshot-Appendix.pdf'),pagesize=landscape(A4),leftMargin=36,rightMargin=36,topMargin=24,bottomMargin=36,title='VerdictOps - actual screenshot evidence').build(appendix,onFirstPage=footer,onLaterPages=footer)
(raw/'captions.txt').write_text('\n\n'.join(captions),encoding='utf-8')
shutil.copy2(capture/'manifest.json',raw/'latest-capture-manifest.json')

contrib=[p('Contribution Declaration - complete and sign','Title'),p('VerdictOps | CS4032 | Two-member submission'),p('Assigned ownership is listed below. Each student must confirm what they actually implemented, tested, reviewed and can explain. AI assistance is disclosed separately. Assigned ownership alone does not establish human authorship.'),table(['Field','Muhammad Jibran / Jibran3134','Alishba Nasir / AlishbaNasir-eng'],[
    ['Registered name (verify)','________________________','________________________'],
    ['Roll number','________________________','________________________'],
    ['Assigned modules','M1, M2, M3, M11, M13, M14','M4, M5, M6, M6i, M7, M8, M9, M10, M10t, M12'],
    ['Actual implementation / testing','Student to describe and verify','Student to describe and verify'],
    ['Actual commits / PRs','Student to verify from Git history','Student to verify from Git history'],
    ['Actual peer reviews','Student to enter genuine reviews','Student to enter genuine reviews'],
    ['Dataset review attestation','Both students reported checking final-test cases','Both students reported checking final-test cases'],
    ['Actual approximate hours','________________________','________________________'],
    ['Signature','________________________','________________________']
]),Spacer(1,18),p('By signing, each student confirms their entries reflect their actual contribution. This sheet is unsigned until the students complete it. No invented signatures, review dates or contribution counts are included.','SmallSubmission')]
SimpleDocTemplate(str(OUT/'Contribution-Sheet-TO-SIGN.pdf'),pagesize=A4,leftMargin=36,rightMargin=36,topMargin=36,bottomMargin=36).build(contrib,onFirstPage=footer,onLaterPages=footer)

shutil.copy2(ROOT/'docs/ai-usage-log.md',OUT/'AI-Usage-Log.md')
with (OUT/'AI-Usage-Log.md').open('a',encoding='utf-8') as f:
    f.write('\n\n| 2026-12-06 | Codex | Deadline packaging | Compiled existing measured training, frozen test, validation-only diagnosis, reviewed retrieval and actual screenshots into a submission report and appendix; paused development/publishing at user request. | No new training, fabricated human reviews/signatures or claim of complete assignment compliance. |\n')
shutil.copytree(ROOT/'docs/decisions',OUT/'Decision-Records',dirs_exist_ok=True)
evidence=OUT/'Measured-Evidence'; evidence.mkdir(exist_ok=True)
sources=[
    'artifacts/scorer-natural-v4-evaluation/comparison.json',
    'artifacts/scorer-natural-v4-evaluation/failure-cases.json',
    'artifacts/scorer-natural-v4-evaluation/numeric-baseline.json',
    'artifacts/scorer-neutral-generation-v1/comparison.json',
    'artifacts/retrieval-review-acceptance.json',
    'artifacts/retrieval-reviewed-evaluation.json',
    'eval/retrieval_queries.json', 'eval/retrieval_baseline.json',
    'docs/validation/rollback.json','docs/validation/verification.json',
    'docs/validation/resources.txt','docs/validation/semantic-evaluation.json'
]
for rel in sources:
    source=ROOT/rel
    if source.is_file(): shutil.copy2(source,evidence/(rel.replace('/','__')))
shutil.copy2(ROOT/'artifacts/Retrieval-Queries-Review.xlsx',OUT/'Retrieval-Queries-Review.xlsx')
(OUT/'README.txt').write_text('''VERDICTOPS - DEADLINE HAND-IN
Repository: https://github.com/Jibran3134/verdict-ops

SUBMIT
1. Project-Report.pdf (report; no more than 10 pages).
2. Screenshot-Appendix.pdf (separate captioned evidence).
3. AI-Usage-Log.md and Decision-Records/ (four ADRs).
4. Contribution-Sheet-TO-SIGN.pdf AFTER BOTH STUDENTS COMPLETE AND SIGN IT.
5. Repository link above; verify that the instructor can access the private repo.
The raw screenshots, measured JSON and completed retrieval workbook support the report.

BEFORE UPLOADING
Enter real registered names, roll numbers, actual contributions/hours and signatures.
Ensure the instructor has access to the private repository.
Open both PDFs and check your course portal's exact file/naming requirements.
If your portal wants one archive, add your signed contribution sheet to this folder
and compress the folder again. The current sheet is UNSIGNED.

HONEST LIMITATIONS
This is the current submission snapshot, not a claim of full assignment completion.
Verdict calibration labels/confusion matrices, final Kubernetes model activation,
full trained-mode browser acceptance, and some real collaboration/screenshot
evidence remain incomplete, as detailed in report page 9.
Historical baseline UI captures do not demonstrate final trained-model acceptance.
Reviewed retrieval exports/new packaging are local and may not yet be on remote main.
Development and GitHub publishing were paused for the deadline at user request.
Weights, credentials, runtime state and private keys are intentionally excluded.
Do not submit the older docs/report.pdf: it predates completed training/results.
''',encoding='utf-8')
inventory=[]
for path in sorted(OUT.rglob('*')):
    if path.is_file(): inventory.append({'file':path.relative_to(OUT).as_posix(),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(OUT/'FILE-MANIFEST.json').write_text(json.dumps(inventory,indent=2),encoding='utf-8')
archive=ROOT/'artifacts/VerdictOps-Submission-2026-12-06.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for path in sorted(OUT.rglob('*')):
        if path.is_file(): z.write(path,OUT.name+'/'+path.relative_to(OUT).as_posix())
print(json.dumps({'folder':str(OUT),'archive':str(archive),'screenshots':len(shots),'report_sections':len(pages),'zip_bytes':archive.stat().st_size},indent=2))
