import hashlib
import hmac
import re
import secrets
import time

from fastapi import HTTPException


def password_hash(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return salt + ":" + digest


def verify_password(password: str, stored: str) -> bool:
    return hmac.compare_digest(password_hash(password, stored.split(":")[0]), stored)


def token_hash(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


INJECTION = re.compile(
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"(?:system|developer)\s*(?:prompt|message)\s*:|"
    r"(?:reveal|print|send|exfiltrate)\s+(?:your\s+)?(?:api.?key|secret|password)|"
    r"<\|(?:im_start|system|assistant)|\[INST\]",
    re.I,
)


def sanitize(text: str) -> tuple[str, int]:
    # Remove whole poisoned lines; models still receive explicit untrusted-data boundaries.
    kept, removed = [], 0
    for line in text.splitlines():
        if INJECTION.search(line):
            removed += 1
        else:
            kept.append(line)
    return "\n".join(kept), removed


class RateLimiter:
    def __init__(self, limit: int = 120, window: int = 60):
        self.limit, self.window = limit, window
        self.entries: dict[str, list[float]] = {}

    def check(self, key: str):
        current = time.monotonic()
        entries = [t for t in self.entries.get(key, []) if t > current - self.window]
        if len(entries) >= self.limit:
            raise HTTPException(429, "Rate limit exceeded", headers={"Retry-After": str(self.window)})
        self.entries[key] = entries + [current]
        if len(self.entries) > 10000:
            self.entries = {k: v for k, v in self.entries.items() if v and v[-1] > current - self.window}
