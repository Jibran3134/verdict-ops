"""Package answer-free inference for reviewed verdict cases, without modifying training data."""

import argparse
import gzip
import hashlib
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from app.agents import GROUPS, feature_scores
from app.retrieval import chunk
from app.schemas import IdeaInput, Profile
from app.scoring_context import scoring_messages
from jobs.capture_verdict_sources import Text, excerpt
from jobs.finetune.merge import ADAPTER_SHA256, sha256
from jobs.finetune.predict_verdict_inputs import CONTEXT_LIMIT

ROOT = Path(__file__).resolve().parents[1]


def resolved_idea(case, case_map):
    value = dict(case['idea'])
    baseline_id = None
    if case['idea_id'].endswith('-b') and re.search(r'\bsame (lab|simulator)\b', value['description'], re.I):
        baseline_id = case['idea_id'][:-1] + 'a'
        baseline = case_map.get(baseline_id)
        if not baseline or baseline['split'] != case['split']:
            raise ValueError('A same-lab reference requires its baseline in the same case family/split')
        value['description'] += '\nBase scope explicitly referred to by "same": ' + baseline['idea']['description']
    return IdeaInput.model_validate(value), baseline_id


def body_text(data, content_type):
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError:
        text = data.decode('cp1252', errors='replace')
    if 'pdf' in content_type:
        import io
        from pypdf import PdfReader

        return '\n'.join(p.extract_text() or '' for p in PdfReader(io.BytesIO(data)).pages)
    if 'html' in content_type:
        parser = Text()
        parser.feed(text)
        text = ''.join(parser.parts)
    return '\n'.join(' '.join(p.split()) for p in text.splitlines() if p.strip())


def evidence_bank(review, snapshot, captures):
    cards = {r['id']: r for r in json.loads(gzip.decompress(snapshot.read_bytes()))}
    sources = json.loads((review / 'sources.json').read_text(encoding='utf-8'))
    captured = {r['evidence_id']: r for r in json.loads((review / 'source-captures-v1.json').read_text(encoding='utf-8'))}
    resolved, audit = {}, []
    for source in sources:
        ident = source['evidence_id']
        if ident.startswith('card_'):
            card_id, suffix = ident.rsplit('#c', 1)
            card = cards.get(card_id)
            if not card or source['url'].rstrip('/') != card['url'].rstrip('/'):
                raise ValueError('Unknown or changed snapshot citation: ' + ident)
            quote = chunk(card['text'])[int(suffix)]
            if quote != source['workbook_context']:
                raise ValueError('Workbook/snapshot excerpt differs: ' + ident)
            resolved[ident] = {'evidence_id': ident, 'card_id': card_id, 'name': card['name'],
                'quote': quote, 'source': card['source'], 'url': card['url'],
                'independent_key': card['independent_key'], 'published_at': card.get('published_at'),
                'fetched_at': card['fetched_at'], 'niche_tags': card.get('niche_tags', []),
                'relevance': 0, 'kind': card.get('kind', 'product')}
            audit.append({'workbook_evidence_id': ident, 'status': 'snapshot_verified', 'runtime_evidence_id': ident})
            continue
        capture = captured.get(ident, {})
        if capture.get('status') != 'retrieved':
            audit.append({'workbook_evidence_id': ident, 'status': 'unavailable', 'detail': capture})
            continue
        raw_path = captures / (ident.split('#')[0] + '.body')
        data = raw_path.read_bytes()
        if hashlib.sha256(data).hexdigest() != capture['body_sha256']:
            raise ValueError('Changed raw capture: ' + ident)
        text = capture['verified_excerpt'] if 'pdf' in capture['content_type'] else body_text(data, capture['content_type'])
        final_url = capture['final_url']
        if 'A required part of this site' in text or ('learn.microsoft.com' in final_url and '/training/browse' in final_url):
            audit.append({'workbook_evidence_id': ident, 'status': 'unusable_content_or_redirect', 'final_url': final_url})
            continue
        quote = excerpt(text, source['workbook_context'])
        if not quote.strip():
            raise ValueError('Empty captured excerpt: ' + ident)
        host = urlsplit(source['url']).hostname.removeprefix('www.')
        kind = 'documentation'
        if host == 'github.com':
            kind = 'proposal' if re.search(r'/(issues|pull)/\d+', source['url']) else 'product'
        elif '/tools/' in source['url'] or '/plugins/' in source['url'] or host in ('pypi.org', 'docs.rs'):
            kind = 'product'
        elif host in ('mail.python.org', 'discuss.python.org', 'community.openai.com', 'bugs.python.org', 'python.org'):
            kind = 'question'
        independent = source['url'].rstrip('/')
        if ident in ('web_port_nmaplegal#c0', 'web_port_nmapman#c0'):
            independent = 'nmap.org:legal-issues'
        runtime_id = capture['card_id'] + '#c0'
        resolved[ident] = {'evidence_id': runtime_id, 'card_id': capture['card_id'], 'name': source['name'],
            'quote': quote, 'source': 'github' if host == 'github.com' else host,
            'url': source['url'], 'independent_key': independent, 'published_at': None,
            'fetched_at': capture['captured_at_utc'], 'niche_tags': ['verdict-evaluation'], 'relevance': 0, 'kind': kind}
        audit.append({'workbook_evidence_id': ident, 'status': 'captured_bounded_excerpt',
            'runtime_evidence_id': runtime_id, 'body_sha256': capture['body_sha256'], 'excerpt': quote,
            'note': 'Original quotation; workbook paraphrase is not substituted for source text'})
    return resolved, audit


def package(review, captures, model, archive, notebook):
    if archive.exists() or notebook.exists():
        raise ValueError('Preserve existing handoffs; choose new archive/notebook paths')
    cases = json.loads((review / 'cases.json').read_text(encoding='utf-8'))
    case_map = {c['idea_id']: c for c in cases}
    evidence, audit = evidence_bank(review, ROOT / 'data/snapshots/public-cards.json.gz', captures)
    rows, contexts = [], []
    for case in cases:
        items = [evidence[i] for i in case['evidence_ids'] if i in evidence]
        if not items:
            raise ValueError('Case has no usable original evidence: ' + case['idea_id'])
        idea, baseline_id = resolved_idea(case, case_map)
        profile = Profile.model_validate(case['profile'])
        contexts.append({'idea_id': case['idea_id'], 'group_id': case['group_id'], 'split': case['split'],
            'idea': idea.model_dump(), 'profile': profile.model_dump(), 'evidence': items,
            'unavailable_workbook_evidence': [i for i in case['evidence_ids'] if i not in evidence],
            'resolved_scope_reference': baseline_id})
        for group, dimensions in GROUPS.items():
            features = {s['dimension']: s['features'] for s in feature_scores(group, idea, profile, items)['scores']}
            for dimension in dimensions:
                rows.append({'example_id': case['idea_id'] + ':' + dimension.value, 'idea_id': case['idea_id'],
                    'dimension': dimension.value, 'evidence_ids': [e['evidence_id'] for e in items[:6]],
                    'messages': scoring_messages(dimension, idea, profile, items, features[dimension.value])})
    # Audit the actual prompt plus the unchanged completion allowance, without target answers.
    from jinja2.sandbox import ImmutableSandboxedEnvironment
    from tokenizers import Tokenizer

    config = json.loads((model / 'tokenizer_config.json').read_text(encoding='utf-8'))
    template = config.get('chat_template') or (model / 'chat_template.jinja').read_text(encoding='utf-8')
    renderer = ImmutableSandboxedEnvironment().from_string(template)
    tokenizer = Tokenizer.from_file(str(model / 'tokenizer.json'))
    lengths = [len(tokenizer.encode(renderer.render(messages=r['messages'], tools=None, add_generation_prompt=True), add_special_tokens=False).ids) for r in rows]
    if max(lengths) + 512 > CONTEXT_LIMIT:
        raise ValueError(f'Longest prompt {max(lengths)} + 512 completion tokens exceeds {CONTEXT_LIMIT}; no inputs were truncated')
    payload = ('\n'.join(json.dumps(r) for r in rows) + '\n').encode()
    assert b'"human_verdict"' not in payload and b'"human_reason"' not in payload
    local = review / archive.stem
    if local.exists():
        raise ValueError('Existing handoff snapshot must be preserved')
    local.mkdir()
    (local / 'inputs.jsonl').write_bytes(payload)
    for name, data in [('case-contexts.json', contexts), ('source-audit.json', audit)]:
        (local / name).write_text(json.dumps(data, indent=2), encoding='utf-8')
    adapter = model.parent / 'scorer-natural-v4-trained/adapter'
    if sha256(adapter / 'adapter_model.safetensors') != ADAPTER_SHA256:
        raise ValueError('Adapter is not the preserved trained model')
    files = {'inputs.jsonl': payload}
    for name in ('adapter_config.json', 'adapter_model.safetensors'):
        files['adapter/' + name] = (adapter / name).read_bytes()
    for name in ('app/__init__.py', 'app/schemas.py', 'jobs/__init__.py', 'jobs/finetune/__init__.py',
                 'jobs/finetune/merge.py', 'jobs/finetune/predict_verdict_inputs.py'):
        files[name] = (ROOT / name).read_bytes()
    files['requirements-verdict-inference.txt'] = b'torch==2.14.1\ntransformers==5.24.1\npeft==0.22.0\naccelerate==1.16.0\npydantic==2.14.4\n'
    manifest = {'purpose': 'Inference only; no fitting or human reference answers', 'examples': len(rows),
        'cases': len(cases), 'adapter_sha256': ADAPTER_SHA256, 'inputs_sha256': hashlib.sha256(payload).hexdigest(),
        'prompt_tokens': {'min': min(lengths), 'max': max(lengths), 'completion_allowance': 512, 'context_limit': CONTEXT_LIMIT},
        'context_note': 'New verdict prompts are audited with a4096-token inference allowance. Original scorer training budget2560 and training data are unchanged.',
        'source_status_counts': {s: sum(r['status'] == s for r in audit) for s in sorted({r['status'] for r in audit})},
        'runtime_equivalence_limit': 'GPU FP16 inference arithmetic differs from CPU FP32 deployment; same pinned base/adapter and locked prompt',
        'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
    files['manifest.json'] = json.dumps(manifest, indent=2).encode()
    archive.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as target:
        for name, data in files.items():
            target.writestr(name, data)
    (local / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    notebook.parent.mkdir(parents=True, exist_ok=True)
    notebook.write_text(json.dumps(make_notebook(archive.name), indent=2), encoding='utf-8')
    print(json.dumps({**manifest, 'archive': str(archive), 'notebook': str(notebook)}, indent=2))


def make_notebook(archive_name='verdict-calibration-inference-v1.zip'):
    def cell(kind, text):
        value = {'cell_type': kind, 'id': hashlib.sha256(text.encode()).hexdigest()[:12],
                 'metadata': {}, 'source': text.splitlines(keepends=True)}
        if kind == 'code':
            value.update(outputs=[], execution_count=None)
        return value
    upload = '''from google.colab import files
from pathlib import Path
import hashlib, json, zipfile, sys, subprocess, time
uploaded = files.upload()
archive = Path('verdict-calibration-inference-v1.zip')
assert archive.name in uploaded, 'Upload verdict-calibration-inference-v1.zip'
root = Path('/content/verdict-calibration-inference-v1')
archive_hash = hashlib.sha256(archive.read_bytes()).hexdigest()
if root.exists():
    assert (root/'.archive-sha256').read_text() == archive_hash, 'Preserve existing outputs; different archive'
else:
    root.mkdir()
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            assert (root/name).resolve().is_relative_to(root.resolve()), 'Unsafe archive path'
        bundle.extractall(root)
    (root/'.archive-sha256').write_text(archive_hash)
manifest = json.loads((root/'manifest.json').read_text())
for name, digest in manifest['files'].items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest() == digest, name
print('Verified', manifest['cases'], 'cases /', manifest['examples'], 'dimension requests. No human answers included.')
'''
    install = '''subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', str(root/'requirements-verdict-inference.txt')], check=True)
'''
    run = '''output = root/'results/predictions.jsonl'
started = time.perf_counter()
try:
    result = subprocess.run([sys.executable, '-u', '-m', 'jobs.finetune.predict_verdict_inputs', 'inputs.jsonl', '--adapter', 'adapter', '--output', str(output), '--resume'], cwd=root)
    exit_code = result.returncode
except KeyboardInterrupt:
    exit_code = 130
output.parent.mkdir(parents=True, exist_ok=True)
(output.parent/'process-status.json').write_text(json.dumps({'exit_code':exit_code,'elapsed_seconds':time.perf_counter()-started,'weight_fitting_performed':False}))
result_zip = Path('/content/verdict-calibration-inference-v1-results.zip')
with zipfile.ZipFile(result_zip, 'w', zipfile.ZIP_DEFLATED) as bundle:
    for file in output.parent.iterdir():
        if file.is_file(): bundle.write(file, file.name)
files.download(str(result_zip))
assert exit_code == 0, 'Preserve the partial ZIP and share the error; do not restart or retrain blindly'
'''
    stem = Path(archive_name).stem
    upload = upload.replace('verdict-calibration-inference-v1', stem)
    run = run.replace('verdict-calibration-inference-v1', stem)
    return {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'accelerator': 'GPU',
        'kernelspec': {'display_name': 'Python 3', 'name': 'python3'},
        'colab': {'name': 'Verdict calibration - inference only'}},
        'cells': [cell('markdown', '# Verdict calibration: score the reviewed cases\nSelect a T4 GPU runtime. This reuses the saved adapter and performs no training. Human verdicts stay on your laptop. Upload the ZIP, install, then run inference and return the results ZIP. Failed attempts stay preserved; rerunning the final cell resumes only unfinished requests.\n'),
                  cell('code', upload), cell('code', install), cell('code', run)]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('review', type=Path)
    parser.add_argument('--captures', type=Path, required=True)
    parser.add_argument('--model', type=Path, required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--notebook', type=Path, required=True)
    args = parser.parse_args()
    package(args.review, args.captures, args.model, args.archive, args.notebook)


if __name__ == '__main__':
    main()
