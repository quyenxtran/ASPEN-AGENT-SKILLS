from __future__ import annotations

import hashlib
import math
import re


TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9_./\\-]*")


class HashEmbeddingModel:
    """Deterministic local embedding for offline sandbox use."""

    def __init__(self, size: int = 256):
        self.size = size

    def embed(self, text: str) -> list[float]:
        values = [0.0] * self.size
        for token in TOKEN_RE.findall(text.lower()):
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % self.size
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            values[bucket] += sign

        magnitude = math.sqrt(sum(value * value for value in values))
        if magnitude == 0:
            return values
        return [value / magnitude for value in values]

