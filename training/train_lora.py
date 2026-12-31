#!/usr/bin/env python3
"""Train a text-specialist LoRA adapter from approved ARASH JSONL examples."""
import argparse, json
from collections import Counter
from pathlib import Path

MODEL_ID = "Qwen/Qwen2-0.5B-Instruct"
MIN_TOTAL, MIN_PER_DOMAIN, MIN_EVAL, MAX_LENGTH = 100, 20, 10, 512

def load_and_validate(path):
    records = []
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip(): continue
        try: row = json.loads(line)
        except json.JSONDecodeError as exc: raise ValueError(f"Invalid JSON line {line_no}: {exc}") from exc
        meta, messages = row.get("metadata") or {}, row.get("messages")
        if not isinstance(messages, list) or len(messages) < 2: raise ValueError(f"Line {line_no}: invalid messages")
        if meta.get("split") not in {"train", "evaluation"}: raise ValueError(f"Line {line_no}: split missing")
        if not meta.get("domain") or not meta.get("sourceLicense"): raise ValueError(f"Line {line_no}: domain/license missing")
        if any(not isinstance(m, dict) or m.get("role") not in {"system","user","assistant"} or not isinstance(m.get("content"),str) for m in messages):
            raise ValueError(f"Line {line_no}: malformed message")
        if messages[-1]["role"] != "assistant" or not messages[-1]["content"].strip(): raise ValueError(f"Line {line_no}: final assistant target missing")
        records.append(row)
    if not records: raise ValueError("Dataset is empty.")
    return records

def check_readiness(rows):
    domains = Counter(r["metadata"]["domain"] for r in rows)
    train = [r for r in rows if r["metadata"]["split"] == "train"]
    evaluation = [r for r in rows if r["metadata"]["split"] == "evaluation"]
    problems = []
    if len(rows) < MIN_TOTAL: problems.append(f"Need {MIN_TOTAL} examples; found {len(rows)}")
    small = {k:v for k,v in domains.items() if v < MIN_PER_DOMAIN}
    if small: problems.append(f"Each included domain needs {MIN_PER_DOMAIN}; insufficient: {small}")
    if len(evaluation) < MIN_EVAL: problems.append(f"Need {MIN_EVAL} held-out examples; found {len(evaluation)}")
    if not train: problems.append("No training split examples")
    if problems: raise ValueError("Dataset not ready:\n- " + "\n- ".join(problems))
    return train, evaluation, dict(domains)

def build_supervised_features(messages, tokenizer, max_length=MAX_LENGTH):
    """Mask system/user tokens so LoRA learns only the approved assistant answer."""
    if not isinstance(messages, list) or len(messages) < 2:
        raise ValueError("Each example needs a prompt and an assistant answer.")
    if messages[-1].get("role") != "assistant" or not str(messages[-1].get("content", "")).strip():
        raise ValueError("The final message must contain the assistant target.")

    prompt_ids = tokenizer.apply_chat_template(
        messages[:-1], tokenize=True, add_generation_prompt=True
    )
    if isinstance(prompt_ids, dict):
        prompt_ids = prompt_ids["input_ids"]
    prompt_ids = list(prompt_ids)
    target_ids = list(tokenizer.encode(messages[-1]["content"], add_special_tokens=False))
    eos_id = tokenizer.eos_token_id
    if eos_id is not None:
        if len(target_ids) >= max_length:
            target_ids = target_ids[:max_length - 1]
        target_ids.append(eos_id)
    else:
        target_ids = target_ids[:max_length]

    prompt_budget = max(0, max_length - len(target_ids))
    if prompt_budget:
        prompt_ids = prompt_ids[-prompt_budget:]
    else:
        prompt_ids = []

    input_ids = prompt_ids + target_ids
    labels = ([-100] * len(prompt_ids)) + target_ids.copy()
    attention_mask = [1] * len(input_ids)
    padding = max_length - len(input_ids)
    input_ids += [tokenizer.pad_token_id] * padding
    labels += [-100] * padding
    attention_mask += [0] * padding
    return {"input_ids": input_ids, "attention_mask": attention_mask, "labels": labels}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--output", default="arash-qwen2-05b-lora")
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--max-length", type=int, default=MAX_LENGTH)
    args = parser.parse_args()
    rows = load_and_validate(args.dataset)
    train_rows, eval_rows, domains = check_readiness(rows)
    print(json.dumps({"model":MODEL_ID,"license":"apache-2.0","total":len(rows),"train":len(train_rows),"evaluation":len(eval_rows),"domains":domains},ensure_ascii=False,indent=2))

    import torch
    from datasets import Dataset
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments, default_data_collator
    from peft import LoraConfig, get_peft_model, TaskType

    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    if tokenizer.pad_token is None: tokenizer.pad_token = tokenizer.eos_token

    def encode(items):
        features = [
            build_supervised_features(r["messages"], tokenizer, args.max_length)
            for r in items
        ]
        return Dataset.from_list(features)

    train_ds, eval_ds = encode(train_rows), encode(eval_rows)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
        device_map="auto" if torch.cuda.is_available() else None
    )
    model = get_peft_model(model, LoraConfig(
        task_type=TaskType.CAUSAL_LM, r=8, lora_alpha=16, lora_dropout=0.05,
        target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"], bias="none"
    ))
    model.print_trainable_parameters()
    training_args = TrainingArguments(
        output_dir=args.output, num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size, per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=4, learning_rate=2e-4, logging_steps=10,
        evaluation_strategy="epoch", save_strategy="epoch", load_best_model_at_end=True,
        metric_for_best_model="eval_loss", greater_is_better=False,
        fp16=torch.cuda.is_available(), report_to="none", save_total_limit=2, seed=42
    )
    trainer = Trainer(model=model, args=training_args, train_dataset=train_ds, eval_dataset=eval_ds,
        data_collator=default_data_collator)
    trainer.train()
    metrics = trainer.evaluate()
    model.save_pretrained(args.output); tokenizer.save_pretrained(args.output)
    manifest = {"baseModel":MODEL_ID,"baseModelLicense":"apache-2.0","adapterMethod":"LoRA",
        "trainedDomains":sorted(domains),"trainingExamples":len(train_rows),"evaluationExamples":len(eval_rows),
        "evaluationMetrics":metrics,"epochs":args.epochs,"weightsUpdated":True,
        "scope":"text-only adapter; not vision, image generation, 3D, rigging or motion"}
    Path(args.output,"arash-training-manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print("TRAINING_COMPLETE")
    print(json.dumps(manifest,ensure_ascii=False,indent=2))

if __name__ == "__main__": main()
