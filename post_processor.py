"""Classical debiasing (Von Neumann) and unbiased utility API (Stage 4)."""

from __future__ import annotations

import secrets


def von_neumann_extract(biased_bits: str) -> str:
    """Debias a binary stream using non-overlapping Von Neumann pairs.

    Mapping:
      - '01' -> '0'
      - '10' -> '1'
      - '00' or '11' -> discarded
    """
    if any(ch not in "01" for ch in biased_bits):
        raise ValueError("Expected a binary bitstream.")
    out: list[str] = []
    limit = len(biased_bits) - (len(biased_bits) % 2)
    for i in range(0, limit, 2):
        pair = biased_bits[i : i + 2]
        if pair == "01":
            out.append("0")
        elif pair == "10":
            out.append("1")
    return "".join(out)


class QuantumEntropyAPI:
    """Demo interface for bounded integers and hex tokens, assuming independent unbiased input."""

    def __init__(self, bit_pool: str) -> None:
        if not bit_pool or any(ch not in "01" for ch in bit_pool):
            raise ValueError("bit_pool must be a non-empty string of '0' and '1'.")
        self._pool = bit_pool
        self._cursor = 0

    @property
    def remaining_bits(self) -> int:
        return len(self._pool) - self._cursor

    def _take_bits(self, count: int) -> str:
        if count < 0:
            raise ValueError("Bit count must be nonnegative.")
        if count > self.remaining_bits:
            raise RuntimeError(
                f"Insufficient debiased bits left ({self.remaining_bits} available, {count} requested). "
                "Increase shots or budget 4x-5x more raw bits for Von Neumann extraction."
            )
        chunk = self._pool[self._cursor : self._cursor + count]
        self._cursor += count
        return chunk

    def randint_rejection(self, low: int, high: int) -> int:
        """Return an unbiased integer in [low, high] inclusive using rejection sampling."""
        if low > high:
            raise ValueError("low must be <= high.")
        span = high - low + 1
        if span == 1:
            return low

        bit_width = (span - 1).bit_length()   # minimal bits to cover 0..span-1 (fewer rejections)
        while True:
            candidate = int(self._take_bits(bit_width), 2)
            if candidate < span:
                return low + candidate

    def random_bits(self, count: int) -> str:
        """Return `count` raw debiased bits."""
        return self._take_bits(count)

    def hex_token(self, num_bytes: int = 16) -> str:
        """Return a lowercase hexadecimal token of `num_bytes` bytes (2 * num_bytes hex chars)."""
        if num_bytes <= 0:
            raise ValueError("num_bytes must be positive.")
        raw_bits = self._take_bits(num_bytes * 8)
        value = int(raw_bits, 2)
        return f"{value:0{num_bytes * 2}x}"


def fallback_secrets_hex(num_bytes: int = 16) -> str:
    """OS-level CSPRNG fallback helper for documentation/comparison."""
    return secrets.token_hex(num_bytes)
