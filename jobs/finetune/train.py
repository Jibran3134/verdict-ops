"""Offline GPU training. Run in Colab/Kaggle with requirements-ml.txt, not the web image."""

import argparse
import json
import hashlib
import importlib.metadata
import time
from pathlib import Path

from jobs.finetune.dataset import encode_training_example, validate_and_split, validate_project_three_way


def verify_resume_dataset(dataset, checkpoint, output):
    checkpoint, output = checkpoint.resolve(), output.resolve()
    if checkpoint.parent != output:
        raise ValueError("Recovery checkpoint must belong to the selected output directory")
    metadata = json.loads((output / "run-metadata.json").read_text(encoding="utf-8"))
    if metadata["dataset_sha256"] != hashlib.sha256(dataset.read_bytes()).hexdigest():
        raise ValueError("Never resume a checkpoint on a different dataset")
    required = ("trainer_state.json", "adapter_model.safetensors", "optimizer.pt", "scheduler.pt")
    if any(not (checkpoint / name).is_file() for name in required):
        raise ValueError("Recovery checkpoint is incomplete")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dataset", type=Path)
    p.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    p.add_argument("--output", type=Path, default=Path("data/models/scorer-lora"))
    p.add_argument("--epochs", type=int, default=2)
    p.add_argument("--qlora", action="store_true")
    p.add_argument("--max-length", type=int, default=2048)
    p.add_argument("--resume-from-checkpoint", type=Path)
    args = p.parse_args()
    if args.max_length < 128:
        p.error("--max-length must be at least 128")
    if args.resume_from_checkpoint:
        verify_resume_dataset(args.dataset, args.resume_from_checkpoint, args.output)
    elif args.output.exists() and any(args.output.iterdir()):
        p.error("Preserve existing output; choose a fresh directory or explicitly resume a checkpoint")
    held_out_path = Path(__file__).resolve().parents[2] / "eval/verdict_labels.json"
    held_out = json.loads(held_out_path.read_text(encoding="utf-8"))
    forbidden = {row[key] for row in held_out for key in ("idea_id", "group_id") if key in row}
    original = [json.loads(line) for line in args.dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    three_way = any(row.get("split") in ("validation", "test") for row in original)
    if three_way:
        train, validation, final_test = validate_project_three_way(args.dataset, forbidden)
    else:
        train, validation = validate_and_split(args.dataset, forbidden)
        final_test = []
    # Imports deliberately delayed so dataset validation and app tests do not require a GPU stack.
    import torch
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
        DataCollatorForSeq2Seq,
        Trainer,
        TrainerCallback,
        TrainingArguments,
    )

    if not torch.cuda.is_available():
        raise SystemExit("A GPU is required for this training command. Use Colab/Kaggle.")
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    # Fail token preflight before allocating model weights or starting a GPU run.
    training = Dataset.from_list(train).map(
        lambda row: encode_training_example(row, tokenizer, args.max_length, pad_to_max_length=False), remove_columns=list(train[0]),
    )
    evaluation = Dataset.from_list(validation).map(
        lambda row: encode_training_example(row, tokenizer, args.max_length, pad_to_max_length=False), remove_columns=list(validation[0]),
    )
    kwargs = {"device_map": "auto", "dtype": torch.float16, "attn_implementation": "sdpa"}
    if args.qlora:
        kwargs["quantization_config"] = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=torch.float16,
            bnb_4bit_use_double_quant=True,
        )
    model = AutoModelForCausalLM.from_pretrained(args.base, **kwargs)
    if args.qlora:
        model = prepare_model_for_kbit_training(model)
    model = get_peft_model(
        model,
        LoraConfig(
            r=16,
            lora_alpha=32,
            lora_dropout=0.05,
            target_modules=["q_proj", "k_proj", "v_proj", "o_proj"],
            task_type="CAUSAL_LM",
        ),
    )
    model.config.use_cache = False

    settings = TrainingArguments(
        output_dir=str(args.output),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        per_device_eval_batch_size=1,
        prediction_loss_only=True,
        gradient_accumulation_steps=8,
        learning_rate=2e-4,
        fp16=True,
        logging_steps=10,
        eval_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        save_total_limit=2,
        report_to="none",
        seed=42,
        gradient_checkpointing=True,
    )
    class RecoveryCheckpoints(TrainerCallback):
        def on_step_end(self, args, state, control, **kwargs):
            if state.global_step and state.global_step % 20 == 0:
                control.should_save = True
            return control

    trainer = Trainer(
        model=model,
        args=settings,
        train_dataset=training,
        eval_dataset=evaluation,
        data_collator=DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True, label_pad_token_id=-100, pad_to_multiple_of=8),
        callbacks=[RecoveryCheckpoints()],
    )
    args.output.mkdir(parents=True, exist_ok=True)
    run = {
        "status": "starting", "dataset_sha256": hashlib.sha256(args.dataset.read_bytes()).hexdigest(),
        "gpu": torch.cuda.get_device_name(0), "cuda": torch.version.cuda,
        "versions": {name: importlib.metadata.version(name) for name in
                     ("torch", "transformers", "peft", "datasets", "accelerate", "bitsandbytes")},
        "base_model": args.base, "epochs": args.epochs, "rank": 16, "learning_rate": 2e-4,
        "batch_size": 1, "gradient_accumulation": 8, "max_length": args.max_length,
        "validation_batch_size": 1, "recovery_checkpoint_steps": 20,
        "resumed_from": str(args.resume_from_checkpoint) if args.resume_from_checkpoint else None,
        "dynamic_padding": True, "qlora": args.qlora, "seed": 42, "checkpoint_selection": "lowest validation loss",
        "train_examples": len(train), "validation_examples": len(validation),
        "final_test_examples_not_used_for_fitting": len(final_test),
    }
    (args.output / "run-metadata.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    started = time.perf_counter()
    result = trainer.train(resume_from_checkpoint=str(args.resume_from_checkpoint) if args.resume_from_checkpoint else None)
    trainer.save_model(str(args.output))
    trainer.save_state()
    tokenizer.save_pretrained(str(args.output))
    run.update(status="completed", elapsed_seconds=time.perf_counter() - started,
               metrics=result.metrics, best_checkpoint=trainer.state.best_model_checkpoint,
               best_validation_loss=trainer.state.best_metric,
               peak_gpu_allocated_bytes=torch.cuda.max_memory_allocated())
    (args.output / "run-metadata.json").write_text(json.dumps(run, indent=2), encoding="utf-8")
    (args.output / "log-history.json").write_text(json.dumps(trainer.state.log_history, indent=2), encoding="utf-8")
    (args.output / "training-settings.json").write_text(
        json.dumps(
            {
                "base": args.base,
                "rank": 16,
                "learning_rate": 2e-4,
                "epochs": args.epochs,
                "batch_size": 1,
                "gradient_accumulation": 8,
                "train_examples": len(train),
                "validation_examples": len(validation),
                "final_test_examples_not_used_for_fitting": len(final_test),
                "split_mode": "three_way" if three_way else "legacy_two_way_no_independent_final_test",
                "qlora": args.qlora,
                "max_length": args.max_length,
            },
            indent=2,
        )
    )
    (args.output / "validation.jsonl").write_text("\n".join(json.dumps(r) for r in validation) + "\n", encoding="utf-8")
    if final_test:
        (args.output / "final-test.jsonl").write_text("\n".join(json.dumps(r) for r in final_test) + "\n", encoding="utf-8")
    print("Adapter saved. Evaluate on held-out human labels before activating.")


if __name__ == "__main__":
    main()
