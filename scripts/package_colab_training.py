"""Package only reviewed data and source code, with a clean unexecuted notebook."""

import argparse
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

from jobs.finetune.pilot import ROOT, write_json


def notebook(bundle_sha):
    def cell(kind, source):
        return {"cell_type": kind, "metadata": {}, "source": source.splitlines(keepends=True),
                **({"execution_count": None, "outputs": []} if kind == "code" else {})}
    return {"nbformat": 4, "nbformat_minor": 5,
        "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}, "accelerator": "GPU"},
        "cells": [
            cell("markdown", "# Reviewed scorer QLoRA run\nSelect a GPU runtime. Upload the matching source/data ZIP below. The notebook contains no credentials or model weights. The reviewed dataset is frozen; final test is not used for fitting or checkpoint selection. Outputs below are initially empty, not claimed experiment results.\n"),
            cell("code", "from google.colab import files\nfrom pathlib import Path\nimport hashlib,json,zipfile\nuploaded=files.upload()\nassert len(uploaded)==1\nraw=next(iter(uploaded.values()))\nassert hashlib.sha256(raw).hexdigest()==" + repr(bundle_sha) + "\narchive=Path('/content/scorer-source.zip');archive.write_bytes(raw)\nroot=Path('/content/verdictops-reviewed');root.mkdir(exist_ok=True)\nwith zipfile.ZipFile(archive) as z:\n    inventory=json.loads(z.read('bundle-manifest.json'))\n    for name in z.namelist():\n        target=(root/name).resolve();assert target.is_relative_to(root.resolve())\n        payload=z.read(name)\n        if name in inventory:assert hashlib.sha256(payload).hexdigest()==inventory[name]\n        if target.exists():assert target.read_bytes()==payload, 'Preserve existing runtime work'\n        else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)\nprint('Source/data integrity verified')\n"),
            cell("code", "import sys,subprocess,venv,os\nimport torch\nassert torch.cuda.is_available(), 'Select a GPU runtime first'\nprint(torch.cuda.get_device_name(0),torch.__version__,torch.version.cuda)\nenvironment=root/'.gpu-venv'\nvenv.EnvBuilder(with_pip=False,system_site_packages=True).create(environment)\npython=str(environment/'bin/python')\nsubprocess.run([sys.executable,'-m','pip','--python',python,'install','-r',str(root/'requirements-colab.txt')],cwd=root,check=True)\ntraining_env={**os.environ,'PYTHONPATH':str(root),'HF_HOME':str(root/'data/runtime/hf-cache'),'TOKENIZERS_PARALLELISM':'false'}\n"),
            cell("code", "subprocess.run([python,'-u','-m','jobs.finetune.train',str(root/'data/training/scorer-natural-v4-reviewed/annotations.jsonl'),'--qlora','--epochs','2','--max-length','2560','--output',str(root/'data/models/scorer-lora')],cwd=root,env=training_env,check=True)\n"),
            cell("markdown", "## Preserve the adapter before evaluation\nThe adapter and its metadata contain real run results. Download and keep them outside Git. A base model is still needed to use the adapter.\n"),
            cell("code", "import shutil\nartifact=shutil.make_archive('/content/scorer-lora-artifact','zip',root/'data/models/scorer-lora')\nfiles.download(artifact)\nprint((root/'data/models/scorer-lora/run-metadata.json').read_text())\n"),
            cell("markdown", "## Final-test inference\nRun after fitting is finished. The fixed stratified 60-example subset is shared with the hosted comparison. Both GPU models receive the same prompts with the gold assistant answer removed. The raw outputs are retained, including schema failures. The project also requires a hosted-model comparison; no hosted results are invented here.\n"),
            cell("code", "for name,extra in [('base',[]),('fine-tuned',['--adapter',str(root/'data/models/scorer-lora')])]:\n    subprocess.run([python,'-u','-m','jobs.finetune.predict',str(root/'data/training/scorer-natural-v4-reviewed/export/test.jsonl'),'--output',str(root/('data/runtime/'+name+'.jsonl')),'--selection',str(root/'eval/scorer-comparison-v4.json'),*extra],cwd=root,env=training_env,check=True)\n"),
        ]}


def build(bundle, notebook_path):
    if bundle.exists() or notebook_path.exists():
        raise ValueError("Preserve existing handoffs; choose fresh output paths")
    files = [*sorted((ROOT / "app").glob("*.py")), *sorted((ROOT / "rubrics").glob("*.json")),
             *sorted((ROOT / "config").glob("*.json")), ROOT / "jobs/__init__.py",
             ROOT / "requirements.txt", ROOT / "requirements-colab.txt", ROOT / "eval/verdict_labels.json", ROOT / "eval/scorer-comparison-v4.json"]
    files += [p for p in (ROOT / "jobs/finetune").glob("*.py") if p.name in ("__init__.py", "dataset.py", "train.py", "predict.py", "compare.py", "merge.py")]
    reviewed = ROOT / "data/training/scorer-natural-v4-reviewed"
    approved = json.loads((reviewed / "manifest.json").read_text(encoding="utf-8"))["files"]
    for name, expected in approved.items():
        path = (reviewed / name).resolve()
        if not path.is_relative_to(reviewed.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Reviewed data does not match its frozen manifest")
        files.append(path)
    files.append(reviewed / "manifest.json")
    inventory = {}
    bundle.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            name = path.relative_to(ROOT).as_posix()
            archive.write(path, name)
            inventory[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        archive.writestr("bundle-manifest.json", json.dumps(inventory, indent=2))
    digest = hashlib.sha256(bundle.read_bytes()).hexdigest()
    notebook_path.parent.mkdir(parents=True, exist_ok=True)
    write_json(notebook_path, notebook(digest))
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    write_json(bundle.with_suffix(".manifest.json"), {"source_commit": revision, "bundle_sha256": digest,
        "files": inventory, "notebook_sha256": hashlib.sha256(notebook_path.read_bytes()).hexdigest(),
        "credentials_included": False, "model_weights_included": False, "notebook_outputs_claimed": False})
    print(json.dumps({"bundle": str(bundle), "notebook": str(notebook_path), "files": len(files), "sha256": digest}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, default=ROOT / "artifacts/scorer-reviewed-colab.zip")
    parser.add_argument("--notebook", type=Path, default=ROOT / "artifacts/Train-Reviewed-Scorer-Colab.ipynb")
    args = parser.parse_args()
    build(args.bundle, args.notebook)


if __name__ == "__main__":
    main()
