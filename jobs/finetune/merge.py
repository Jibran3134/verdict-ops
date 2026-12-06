"""Package the existing reviewed-run adapter for offline serving. No training."""

import argparse
import hashlib
import importlib.metadata
import json
import time
import zipfile
from pathlib import Path

BASE = "Qwen/Qwen2.5-1.5B-Instruct"
REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
ADAPTER_SHA256 = "b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def check_inputs(adapter, output, expected_sha256):
    if output.exists():
        raise ValueError("Output exists; preserve it and inspect before repeating")
    config = json.loads((adapter / "adapter_config.json").read_text(encoding="utf-8"))
    if config["base_model_name_or_path"] != BASE:
        raise ValueError("Unexpected base model")
    actual = sha256(adapter / "adapter_model.safetensors")
    if actual != expected_sha256:
        raise ValueError("Adapter SHA256 does not match the saved training run")
    return actual


def configure_greedy(config):
    config.do_sample = False
    config.repetition_penalty = 1.0
    # Clear inherited sampling-only options before Transformers' strict save validation.
    config.temperature = None
    config.top_p = None
    config.top_k = None
    config.validate(strict=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("adapter", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-adapter-sha256", default=ADAPTER_SHA256)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    actual = check_inputs(args.adapter, args.output, args.expected_adapter_sha256)
    if args.archive and args.archive.exists():
        parser.error("Archive exists; preserve previous outputs")
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

    started = time.perf_counter()
    generation_config = GenerationConfig.from_pretrained(BASE, revision=REVISION)
    configure_greedy(generation_config)
    print("Greedy generation configuration passed strict validation.", flush=True)
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "status": "started", "base_model": BASE, "base_revision": REVISION,
        "base_revision_note": "Pinned revision used for restored validation; original training revision was not recorded.",
        "adapter_sha256": actual, "weight_fitting_performed": False,
        "dtype": "float16", "merge_device": "cpu", "repetition_penalty": 1.0,
        "versions": {name: importlib.metadata.version(name) for name in ("torch", "transformers", "peft")},
    }
    path = args.output / "serving-manifest.json"
    try:
        print("Loading pinned base in CPU memory; this packages weights without training.", flush=True)
        base = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, dtype=torch.float16,
                                                  device_map="cpu", attn_implementation="sdpa")
        adapted = PeftModel.from_pretrained(base, str(args.adapter), is_trainable=False)
        merged = adapted.merge_and_unload(safe_merge=True)
        merged.eval()
        merged.generation_config = generation_config
        merged.save_pretrained(args.output, safe_serialization=True, max_shard_size="2GB")
        # Handoff ZIPs may omit the template file; use the complete pinned base tokenizer.
        AutoTokenizer.from_pretrained(BASE, revision=REVISION).save_pretrained(args.output)
        manifest.update(status="completed", elapsed_seconds=time.perf_counter() - started,
                        files={p.name: {"bytes": p.stat().st_size, "sha256": sha256(p)}
                               for p in sorted(args.output.iterdir()) if p.is_file()})
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        if args.archive:
            args.archive.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(args.archive, "x", compression=zipfile.ZIP_STORED) as archive:
                for item in sorted(args.output.iterdir()):
                    if item.is_file():
                        archive.write(item, item.name)
            print(json.dumps({"archive": str(args.archive), "bytes": args.archive.stat().st_size,
                              "sha256": sha256(args.archive)}), flush=True)
        print("Packaging complete. Serving and end-to-end checks are still required.", flush=True)
    except Exception as exc:
        manifest.update(status="failed", elapsed_seconds=time.perf_counter() - started,
                        error=f"{type(exc).__name__}: {exc}")
        path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        raise


if __name__ == "__main__":
    main()
