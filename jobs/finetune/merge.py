import argparse


def main():
    p = argparse.ArgumentParser()
    p.add_argument("adapter")
    p.add_argument("output")
    args = p.parse_args()
    from peft import AutoPeftModelForCausalLM
    from transformers import AutoTokenizer

    model = AutoPeftModelForCausalLM.from_pretrained(args.adapter, device_map="cpu")
    model.merge_and_unload().save_pretrained(args.output, safe_serialization=True)
    AutoTokenizer.from_pretrained(args.adapter).save_pretrained(args.output)


if __name__ == "__main__":
    main()
