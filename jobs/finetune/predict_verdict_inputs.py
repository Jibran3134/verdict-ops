"""Inference only on separate verdict cases. No human verdicts, training or hosted API calls."""

import argparse
import json
import time
from pathlib import Path

from app.schemas import DimensionScore
from jobs.finetune.merge import ADAPTER_SHA256, BASE, REVISION, sha256

CONTEXT_LIMIT = 4096

def load_inputs(path):
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if not rows or len({r['example_id'] for r in rows}) != len(rows):
        raise ValueError('Missing or duplicate inference inputs')
    for row in rows:
        if not row['idea_id'].startswith('verdict-v1-'):
            raise ValueError('Only separate verdict-case inputs are allowed')
        if [m['role'] for m in row['messages']] != ['system', 'user']:
            raise ValueError('Only system/user messages are allowed; no reference answers')
        if 'human_verdict' in row or 'human_reason' in row:
            raise ValueError('Human reference answers must remain local')
        context = json.loads(row['messages'][1]['content'])

        def check_keys(value):
            if isinstance(value, dict):
                if {'human_verdict', 'human_reason'} & value.keys():
                    raise ValueError('Human reference answers must remain local')
                for item in value.values():
                    check_keys(item)
            elif isinstance(value, list):
                for item in value:
                    check_keys(item)

        check_keys(context)
    return rows


def validated_score(text, row):
    value = json.loads(text)
    if not isinstance(value, dict):
        raise ValueError('Expected score object')
    assessment = value.pop('assessment', None) or {}
    if not isinstance(assessment, dict) or any(v is not None and not isinstance(v, str) for v in assessment.values()):
        raise ValueError('Invalid gate assessment')
    if 'scores' in value:
        if not isinstance(value['scores'], list) or len(value['scores']) != 1:
            raise ValueError('Expected one score')
        value = value['scores'][0]
    score = DimensionScore.model_validate(value)
    if score.dimension.value != row['dimension'] or score.rubric_version != 'v1':
        raise ValueError('Wrong dimension or rubric')
    if not set(score.evidence_ids) <= set(row['evidence_ids']):
        raise ValueError('Unknown citation')
    if score.score is None and (score.confidence != 0 or score.evidence_ids):
        raise ValueError('Invalid abstention')
    score.model = 'scorer-natural-v4'
    return score.model_dump(mode='json'), assessment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inputs', type=Path)
    parser.add_argument('--adapter', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    rows = load_inputs(args.inputs)
    if sha256(args.adapter / 'adapter_model.safetensors') != ADAPTER_SHA256:
        parser.error('Adapter differs from the saved reviewed training run')
    configuration = json.loads((args.adapter / 'adapter_config.json').read_text(encoding='utf-8'))
    if configuration.get('base_model_name_or_path') != BASE:
        parser.error('Adapter configuration belongs to another base model')
    identity = {'inputs_sha256': sha256(args.inputs), 'adapter_sha256': ADAPTER_SHA256,
                'adapter_config_sha256': sha256(args.adapter / 'adapter_config.json'),
                'base': BASE, 'base_revision': REVISION, 'max_new_tokens': 512, 'context_limit': CONTEXT_LIMIT,
                'repetition_penalty': 1.0, 'greedy': True, 'weight_fitting_performed': False,
                'reference_answers_uploaded': False, 'hosted_api_calls': False,
                'execution': 'GPU FP16 base plus saved adapter, merged in memory; CPU deployment uses FP32 arithmetic'}
    metadata = args.output.with_suffix('.settings.json')
    completed = set()
    if args.output.exists():
        if not args.resume or not metadata.exists():
            parser.error('Output exists: preserve it; use --resume only for identical inputs/settings')
        previous = json.loads(metadata.read_text(encoding='utf-8'))
        if any(previous.get(k) != v for k, v in identity.items()):
            parser.error('Resume settings/input hashes differ')
        for line in args.output.read_text(encoding='utf-8').splitlines():
            record = json.loads(line)
            if record['example_id'] in completed:
                parser.error('Duplicate saved output')
            completed.add(record['example_id'])
        if not completed <= {r['example_id'] for r in rows}:
            parser.error('Saved output belongs to other cases')
    if len(completed) == len(rows):
        print('All inputs already scored; no new inference')
        return
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not torch.cuda.is_available():
        parser.error('Select a Colab GPU runtime; this command performs inference, not training')
    tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
    tokenizer.pad_token = tokenizer.eos_token
    for row in rows:
        ids = tokenizer.apply_chat_template(row['messages'], add_generation_prompt=True, tokenize=True, return_dict=False)
        if len(ids) + 512 > CONTEXT_LIMIT:
            parser.error(f"Input {row['example_id']} exceeds the fixed context budget; no truncation allowed")
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, device_map='auto',
                dtype=torch.float16, attn_implementation='sdpa')
    model = PeftModel.from_pretrained(model, str(args.adapter), is_trainable=False).merge_and_unload(safe_merge=True)
    model.eval()
    model.requires_grad_(False)
    model.config.use_cache = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    settings = {**identity, 'gpu': torch.cuda.get_device_name(0), 'examples': len(rows),
                'latency_scope': 'Tokenization/generation/decoding, excluding model load',
                'gpu_cost': 'Not measured; no hosted API calls'}
    metadata.write_text(json.dumps(settings, indent=2), encoding='utf-8')
    with args.output.open('a' if args.resume else 'w', encoding='utf-8') as stream:
        for row in rows:
            if row['example_id'] in completed:
                continue
            attempts = []
            score = assessment = None
            for attempt in range(2):
                torch.cuda.synchronize()
                start = time.perf_counter()
                ids = tokenizer.apply_chat_template(row['messages'], add_generation_prompt=True,
                            return_tensors='pt', return_dict=False).to(model.device)
                with torch.inference_mode():
                    generated = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                        max_new_tokens=512, do_sample=False, use_cache=True, repetition_penalty=1.0,
                        pad_token_id=tokenizer.eos_token_id)
                text = tokenizer.decode(generated[0, ids.shape[1]:], skip_special_tokens=True)
                torch.cuda.synchronize()
                item = {'attempt': attempt + 1, 'output': text, 'latency_ms': (time.perf_counter() - start) * 1000,
                        'tokens_in': ids.shape[1], 'tokens_out': generated.shape[1] - ids.shape[1]}
                try:
                    score, assessment = validated_score(text, row)
                except (ValueError, TypeError, KeyError) as exc:
                    item['validation_error'] = str(exc)
                attempts.append(item)
                if score is not None:
                    break
            result = {'example_id': row['example_id'], 'status': 'valid' if score is not None else 'invalid_after_retry',
                      'score': score, 'assessment': assessment, 'attempts': attempts,
                      'cost_usd': 0, 'weight_fitting_performed': False}
            stream.write(json.dumps(result) + '\n')
            stream.flush()
            completed.add(row['example_id'])
            print(json.dumps({'completed': len(completed), 'total': len(rows), 'status': result['status']}), flush=True)


if __name__ == '__main__':
    main()
