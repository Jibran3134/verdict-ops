"""Offline model runtime. Supply merged model files on /models/scorer; no runtime downloads."""

import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

model = tokenizer = None


@asynccontextmanager
async def lifespan(app):
    global model, tokenizer
    from transformers import AutoModelForCausalLM, AutoTokenizer

    path = os.getenv("MODEL_PATH", "/models/scorer")
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(path, local_files_only=True, device_map="auto")
    yield


app = FastAPI(lifespan=lifespan, title="VerdictOps fine-tuned model runtime")


class Completion(BaseModel):
    model: str
    messages: list[dict[str, str]]
    temperature: float = 0
    max_tokens: int = Field(default=1000, ge=1, le=1500)
    response_format: dict | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    if model is None:
        raise HTTPException(503, "Model not loaded")
    return {"status": "ready"}


@app.post("/v1/chat/completions")
def completion(payload: Completion):
    import torch

    encoded = tokenizer.apply_chat_template(
        payload.messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
    ).to(model.device)
    with torch.inference_mode():
        generated = model.generate(
            **encoded, max_new_tokens=payload.max_tokens, do_sample=False, pad_token_id=tokenizer.eos_token_id
        )
    start = encoded["input_ids"].shape[1]
    text = tokenizer.decode(generated[0][start:], skip_special_tokens=True)
    return {
        "id": f"local-{int(time.time())}",
        "model": payload.model,
        "choices": [{"message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": start, "completion_tokens": generated.shape[1] - start},
    }
