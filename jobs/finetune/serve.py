"""Offline model runtime. Supply merged model files on /models/scorer; no runtime downloads."""

import os
import json
import time
from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.schemas import Dimension, DimensionScore

model = tokenizer = None
generation_lock = Lock()


@asynccontextmanager
async def lifespan(app):
    global model, tokenizer
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    path = os.getenv("MODEL_PATH", "/models/scorer")
    tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        path, local_files_only=True, device_map="auto",
        dtype="auto" if torch.cuda.is_available() else torch.float32, attn_implementation="sdpa"
    )
    model.eval()
    yield
    model = tokenizer = None


app = FastAPI(lifespan=lifespan, title="VerdictOps fine-tuned model runtime")


class Completion(BaseModel):
    model: str
    messages: list[dict[str, str]]
    temperature: float = 0
    max_tokens: int = Field(default=1000, ge=1, le=1500)
    response_format: dict | None = None


class ScoreRequest(Completion):
    dimension: Dimension
    evidence_ids: list[str]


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
    # Four validators run in parallel. Do not leave requests queued behind a
    # single CPU generator until their upstream HTTP deadlines expire.
    if not generation_lock.acquire(blocking=False):
        raise HTTPException(503, "Local model busy; retry or use hosted fallback")
    try:
        return generate_completion(payload)
    finally:
        generation_lock.release()


def generate_completion(payload: Completion):
    import torch

    if model is None or tokenizer is None:
        raise HTTPException(503, "Model not loaded")
    encoded = tokenizer.apply_chat_template(
        payload.messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
    ).to(model.device)
    with torch.inference_mode():
        generated = model.generate(
            **encoded, max_new_tokens=payload.max_tokens, do_sample=False,
            repetition_penalty=1.0, pad_token_id=tokenizer.eos_token_id,
            # A measured 2318-token CPU prefill exhausted 90s before JSON finished.
            # Keep a finite deadline while allowing the reviewed context to decode.
            max_time=180,
        )
    start = encoded["input_ids"].shape[1]
    text = tokenizer.decode(generated[0][start:], skip_special_tokens=True)
    return {
        "id": f"local-{int(time.time())}",
        "model": payload.model,
        "choices": [{"message": {"role": "assistant", "content": text}}],
        "usage": {"prompt_tokens": start, "completion_tokens": generated.shape[1] - start},
    }


@app.post("/score")
def score(payload: ScoreRequest):
    response = completion(payload)
    try:
        parsed = json.loads(response["choices"][0]["message"]["content"])
        result = DimensionScore.model_validate(parsed)
        if result.dimension != payload.dimension or result.rubric_version != "v1":
            raise ValueError("Wrong dimension or rubric")
        if not set(result.evidence_ids) <= set(payload.evidence_ids):
            raise ValueError("Unknown evidence ID")
        if result.score is None and (result.confidence != 0 or result.evidence_ids):
            raise ValueError("Invalid abstention")
    except (ValueError, TypeError) as exc:
        # The application owns the bounded retry and hosted fallback; never invent a score here.
        raise HTTPException(502, "Model returned an invalid dimension score") from exc
    return {"score": result.model_dump(mode="json"), "usage": response["usage"]}
