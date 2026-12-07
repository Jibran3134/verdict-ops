"""M5: the only runtime component allowed to make public HTTP requests."""

import asyncio
import json
import os
import re
import time
from urllib.parse import urlsplit

import httpx
from protego import Protego

from app.db import Repository, cache
from app.security import sanitize, token_hash

USER_AGENT = "VerdictOps/0.1 (academic public-data research; rate-limited)"
ALLOWED_HOSTS = {
    "hacker-news.firebaseio.com", "api.github.com", "api.stackexchange.com", "oauth.reddit.com",
    "yc-oss.github.io",  # Explicitly disclosed public YC directory mirror; not an official YC API.
}
_locks: dict[str, asyncio.Lock] = {}
_last: dict[str, float] = {}
_robots: dict[str, tuple[float, Protego]] = {}


class SourcePolicyError(ValueError):
    pass


async def client_request(method: str, url: str, **kwargs):
    # Explicitly configured proxies may be used in deployment; never inherit an accidental host proxy.
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(30), follow_redirects=False, trust_env=False
    ) as client:
        return await client.request(method, url, **kwargs)


async def fetch(repo: Repository, url: str, run_id: str | None = None, fresh: bool = False) -> dict:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS or parts.port not in (None, 443):
        raise SourcePolicyError("URL is outside the HTTPS source allow-list")
    if parts.username or parts.password:
        raise SourcePolicyError("Credentials in URLs are forbidden")
    if fresh and not run_id:
        raise ValueError("An explicit refresh requires a budgeted run")
    # Explicit refreshes fetch once per run; resuming an approved run reuses its successful requests.
    key = "fetch:" + token_hash(url) + (":" + run_id if fresh else "")
    found = repo.one(cache, key=key)
    if found and found["expires_at"] > time.time():
        if run_id:
            repo.trace(run_id, "tools", "tool_call", tool="fetch", input=url, cache_hit=True)
        return found["data"]
    if run_id:
        repo.reserve(run_id, pages=1)
    host = parts.hostname
    lock = _locks.setdefault(host, asyncio.Lock())
    async with lock:
        delay = max(0, 1.05 - (time.monotonic() - _last.get(host, 0)))
        await asyncio.sleep(delay)
        _last[host] = time.monotonic()
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if host == "api.github.com" and os.getenv("GITHUB_TOKEN"):
            headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
        if host == "oauth.reddit.com":
            token = os.getenv("REDDIT_ACCESS_TOKEN")
            if not token:
                raise ValueError("REDDIT_ACCESS_TOKEN is required")
            headers["Authorization"] = "Bearer " + token
        robot_state = _robots.get(host)
        if not robot_state or robot_state[0] < time.time() - 3600:
            response = await client_request(
                "GET", f"https://{host}/robots.txt", headers={"User-Agent": USER_AGENT}
            )
            api_missing_route = False
            if host == "api.stackexchange.com" and response.status_code == 400:
                # Stack Exchange represents a missing route as HTTP 400 + error_id 404.
                # Only this documented/observed no_method response means robots.txt is absent.
                try:
                    error = response.json()
                    api_missing_route = (
                        error.get("error_id") == 404 and error.get("error_name") == "no_method"
                    )
                except ValueError:
                    pass
            if response.status_code == 404 or api_missing_route:
                parser = Protego.parse("User-agent: *\nDisallow:\n")
            elif response.status_code == 200:
                if len(response.content) > 512000:
                    raise SourcePolicyError("robots.txt exceeds the permitted parsing size")
                parser = Protego.parse(response.text)
            else:
                raise SourcePolicyError(f"Cannot verify robots.txt for {host}: HTTP {response.status_code}")
            _robots[host] = (time.time(), parser)
        if not _robots[host][1].can_fetch(url, USER_AGENT):
            if run_id:
                repo.trace(
                    run_id,
                    "tools",
                    "decision",
                    decision="source_blocked",
                    input=url,
                    error="robots.txt disallows this URL",
                )
            raise SourcePolicyError("robots.txt disallows this URL")
        crawl_delay = _robots[host][1].crawl_delay(USER_AGENT) or 0
        if crawl_delay > 30:
            raise SourcePolicyError("Source crawl-delay exceeds the request window")
        await asyncio.sleep(max(0, max(1.05, float(crawl_delay)) - (time.monotonic() - _last[host])))
        _last[host] = time.monotonic()
        response = None
        for attempt in range(3):
            response = await client_request("GET", url, headers=headers)
            if response.status_code not in (429, 500, 502, 503, 504):
                break
            try:
                delay = min(30, max(1, int(response.headers.get("Retry-After", 2**attempt))))
            except ValueError:
                delay = 2**attempt
            await asyncio.sleep(delay)
        assert response is not None
        response.raise_for_status()
        if len(response.content) > 3_000_000:
            raise ValueError("Source response exceeds 3 MB")
        data = response.json()
        # Recursively sanitise public text, preserving JSON structure.
        blocked = 0

        def clean(value):
            nonlocal blocked
            if isinstance(value, str):
                safe, count = sanitize(value)
                blocked += count
                return safe
            if isinstance(value, list):
                return [clean(v) for v in value]
            if isinstance(value, dict):
                return {k: clean(v) for k, v in value.items()}
            return value

        result = {"data": clean(data), "blocked_injections": blocked, "url": url}
        repo.remove(cache, key=key)
        repo.add(cache, key=key, data=result, expires_at=time.time() + 21600)
        if run_id:
            repo.trace(
                run_id,
                "tools",
                "tool_call",
                tool="fetch",
                input=url,
                blocked_injections=blocked,
                output={"status": response.status_code},
            )
        return result


async def model_call(repo: Repository, payload: dict) -> dict:
    run_id = payload["run_id"]
    mode = payload.get("mode", "hosted")
    if mode == "local":
        base = os.getenv("LOCAL_MODEL_URL", "http://model-runtime:8080/v1")
        model = os.getenv("LOCAL_MODEL_NAME", "scorer-lora")
        key = "local"
    else:
        base = os.getenv("HOSTED_BASE_URL", "https://api.openai.com/v1")
        model, key = os.getenv("HOSTED_MODEL"), os.getenv("HOSTED_API_KEY")
        if not model or not key:
            raise ValueError("Hosted model is not configured")
        if not base.startswith("https://"):
            raise ValueError("Hosted model endpoint must use HTTPS")
    messages = payload["messages"]
    max_output = min(1500, payload.get("max_tokens", 900))
    groq_reasoning = mode != "local" and urlsplit(base).hostname == "api.groq.com" and model.startswith("openai/gpt-oss-")
    if groq_reasoning:
        # GPT-OSS completion limits include reasoning tokens as in the recorded comparison.
        max_output = 1500
    request_body = {
        "model": model, "messages": messages, "temperature": 0,
        "response_format": {"type": "json_object"},
    }
    if groq_reasoning:
        from app.structured_output import groq_json_schema

        dimension = payload.get("dimension")
        if not dimension:
            # Only a trusted scorer system instruction selects this contract.
            # Ideation and quoted source content must not be forced into scores.
            for message in messages:
                if message.get("role") == "system":
                    match = re.match(r"Apply the locked ([a-z_]+)@v1 rubric", message.get("content", ""))
                    if match:
                        dimension = match.group(1)
                        break
        if dimension:
            request_body["response_format"] = groq_json_schema(dimension, include_assessment=True)
        request_body.update(max_completion_tokens=max_output, reasoning_effort="low")
    else:
        request_body["max_tokens"] = max_output
    # UTF-8 bytes are a conservative upper bound for byte-level tokenizer input.
    input_upper = len(json.dumps(messages).encode("utf-8")) + 256
    # Local token usage still consumes the token budget, but incurs no hosted API bill.
    # Electricity/hardware costs are unmeasured, not estimated from hosted token prices.
    input_price = 0.0 if mode == "local" else float(os.getenv("TOKEN_PRICE_INPUT_PER_MILLION", "1"))
    output_price = 0.0 if mode == "local" else float(os.getenv("TOKEN_PRICE_OUTPUT_PER_MILLION", "4"))
    reservation = (input_upper * input_price + max_output * output_price) / 1e6
    repo.reserve(run_id, dollars=reservation, tokens=input_upper + max_output)
    started = time.perf_counter()
    settled = False
    try:
        rate_waited = 0.0
        for rate_attempt in range(3):
            response = await client_request(
                "POST", base.rstrip("/") + "/chat/completions",
                headers={"Authorization": "Bearer " + key}, json=request_body,
                timeout=200 if mode == "local" else 30,
            )
            if mode == "local" or response.status_code != 429 or rate_attempt == 2:
                break
            try:
                delay = float(response.headers["retry-after"])
            except (KeyError, ValueError):
                match = re.search(r"try again in ([0-9.]+)s", response.text)
                delay = float(match.group(1)) if match else 2.0
            # A short second rejection can occur after the provider's first
            # estimate. Honor it within a single bounded minute of total waiting.
            if not 0 <= delay <= 59.5 or rate_waited + delay + 0.5 > 60:
                response.raise_for_status()
            repo.trace(run_id, payload.get("agent", "scorer"), "decision",
                       decision="provider_rate_limit_wait", model=model, wait_seconds=delay + 0.5)
            await asyncio.sleep(delay + 0.5)
            rate_waited += delay + 0.5
        response.raise_for_status()
        output = response.json()
        usage = output.get("usage", {})
        # Charge the full reservation if a provider omits usage rather than invent zero cost.
        actual = (
            usage.get("prompt_tokens", input_upper) * input_price
            + usage.get("completion_tokens", max_output) * output_price
        ) / 1e6
        reserved_tokens = input_upper + max_output
        actual_tokens = usage.get("prompt_tokens", input_upper) + usage.get("completion_tokens", max_output)
        repo.settle(run_id, reservation, min(reservation, actual), reserved_tokens=reserved_tokens,
                    actual_tokens=min(reserved_tokens, actual_tokens))
        settled = True
        repo.trace(
            run_id,
            payload.get("agent", "scorer"),
            "llm_call",
            model=model,
            input=messages,
            output=output["choices"][0]["message"]["content"],
            tokens_in=usage.get("prompt_tokens", input_upper),
            tokens_out=usage.get("completion_tokens", max_output),
            cost_usd=min(reservation, actual),
            latency_ms=round((time.perf_counter() - started) * 1000),
        )
        return {"text": output["choices"][0]["message"]["content"], "model": model}
    except Exception as exc:
        if isinstance(exc, httpx.HTTPStatusError):
            try:
                provider_error = exc.response.json().get("error", {})
                if not isinstance(provider_error, dict):
                    provider_error = {}
            except (ValueError, AttributeError):
                provider_error = {}
            repo.trace(run_id, payload.get("agent", "scorer"), "llm_error", model=model,
                       error=type(exc).__name__, status_code=exc.response.status_code,
                       provider_code=str(provider_error.get("code", ""))[:100],
                       message=str(provider_error.get("message", "")).replace(key, "[redacted]")[:500])
        # A timeout can occur after the provider processed a call. Keep its reservation charged.
        if not settled:
            if isinstance(exc, httpx.HTTPStatusError) and (
                exc.response.status_code == 429 or (mode == "local" and exc.response.status_code == 503)
            ):
                # Our runtime's admission guard rejects before generation; no
                # inference occurred, unlike an ambiguous timeout/provider error.
                repo.settle(run_id, reservation, 0, reserved_tokens=input_upper + max_output, actual_tokens=0)
            else:
                repo.settle(run_id, reservation, reservation)
        raise
