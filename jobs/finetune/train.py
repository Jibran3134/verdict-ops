"""Offline GPU training. Run in Colab/Kaggle with requirements-ml.txt, not the web image."""

import argparse
import json
from pathlib import Path

from jobs.finetune.dataset import validate_and_split


def main():
    p = argparse.ArgumentParser()
    p.add_argument("dataset", type=Path)
    p.add_argument("--base", default="Qwen/Qwen2.5-1.5B-Instruct")
    p.add_argument("--output", type=Path, default=Path("data/models/scorer-lora"))
    p.add_argument("--epochs", type=int, default=2)
    p.add_argument("--qlora", action="store_true")
    args = p.parse_args()
    # Imports deliberately delayed so dataset validation and app tests do not require a GPU stack.
    import torch
    from datasets import Dataset
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training
    from transformers import (
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
        Trainer,
        TrainingArguments,
        default_data_collator,
    )

    if not torch.cuda.is_available():
        raise SystemExit("A GPU is required for this training command. Use Colab/Kaggle.")
    held_out_path = Path("eval/verdict_labels.json")
    held_out = json.loads(held_out_path.read_text()) if held_out_path.exists() else []
    train, test = validate_and_split(args.dataset, {row[key] for row in held_out for key in ("idea_id", "group_id") if key in row})
    tokenizer = AutoTokenizer.from_pretrained(args.base)
    tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    kwargs = {"device_map": "auto", "torch_dtype": torch.float16}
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

    def encode(row):
        messages = row["messages"]
        prompt = tokenizer.apply_chat_template(messages[:-1], tokenize=False, add_generation_prompt=True)
        full = tokenizer.apply_chat_template(messages, tokenize=False)
        result = tokenizer(full, truncation=True, max_length=1536, padding="max_length")
        prompt_length = len(tokenizer(prompt, add_special_tokens=False)["input_ids"])
        result["labels"] = [
            -100 if i < prompt_length or mask == 0 else token
            for i, (token, mask) in enumerate(zip(result["input_ids"], result["attention_mask"]))
        ]
        return result

    training = Dataset.from_list(train).map(encode, remove_columns=list(train[0]))
    evaluation = Dataset.from_list(test).map(encode, remove_columns=list(test[0]))
    settings = TrainingArguments(
        output_dir=str(args.output),
        num_train_epochs=args.epochs,
        per_device_train_batch_size=1,
        gradient_accumulation_steps=8,
        learning_rate=2e-4,
        fp16=True,
        logging_steps=10,
        eval_strategy="epoch",
        save_strategy="epoch",
        report_to="none",
        seed=42,
        gradient_checkpointing=True,
    )
    trainer = Trainer(
        model=model,
        args=settings,
        train_dataset=training,
        eval_dataset=evaluation,
        data_collator=default_data_collator,
    )
    trainer.train()
    trainer.save_model(str(args.output))
    tokenizer.save_pretrained(str(args.output))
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
                "test_examples": len(test),
                "qlora": args.qlora,
            },
            indent=2,
        )
    )
    (args.output / "test.jsonl").write_text("\n".join(json.dumps(r) for r in test) + "\n")
    print("Adapter saved. Evaluate on held-out human labels before activating.")


if __name__ == "__main__":
    main()
