"""Statistical randomness validation suite (Stage 3: Statistical Audit)."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, asdict

from scipy.stats import chisquare, norm


@dataclass
class AuditReport:
    source: str
    length: int
    zero_pct: float
    one_pct: float
    shannon_entropy: float
    chi2_stat: float
    chi2_p_value: float
    runs_count: int
    runs_z_score: float
    runs_p_value: float
    verdict: str

    def to_dict(self) -> dict:
        return asdict(self)


def generate_classical_prng_bits(length: int, seed: int = 42) -> str:
    """Baseline bitstream from Python's Mersenne Twister (`random` module)."""
    rng = random.Random(seed)
    return "".join("1" if rng.random() >= 0.5 else "0" for _ in range(length))


def shannon_entropy_per_bit(bitstream: str) -> float:
    """Binary Shannon entropy H = -sum p log2 p, in [0, 1] bits per bit."""
    n = len(bitstream)
    if n == 0:
        return 0.0
    n1 = bitstream.count("1")
    h = 0.0
    for c in (n - n1, n1):
        if c:
            p = c / n
            h -= p * math.log2(p)
    return h


def wald_wolfowitz_runs_test(bitstream: str) -> tuple[int, float, float]:
    """Two-sided Wald-Wolfowitz runs test. Returns (runs, z, p_value)."""
    n = len(bitstream)
    if n < 20:
        raise ValueError("Runs test requires at least 20 binary observations.")
    n1 = bitstream.count("1")
    n0 = n - n1
    if n0 == 0 or n1 == 0:
        return 1, 0.0, 0.0  # degenerate stream: no meaningful z-score
    runs = 1 + sum(1 for i in range(1, n) if bitstream[i] != bitstream[i - 1])
    mu = 2.0 * n0 * n1 / n + 1.0
    var = 2.0 * n0 * n1 * (2.0 * n0 * n1 - n) / (n * n * (n - 1.0))
    if var <= 0:
        return runs, 0.0, 1.0
    z = (runs - mu) / math.sqrt(var)
    return runs, float(z), float(2.0 * norm.sf(abs(z)))


def byte_uniformity_test(data: bytes) -> tuple[float, float]:
    """Chi-square over the 256 byte values (needs >= ~1280 bytes for valid expected counts)."""
    if len(data) < 1280:
        raise ValueError("Byte-level chi-square requires at least 1,280 bytes (five expected per bin).")
    counts = [0] * 256
    for b in data:
        counts[b] += 1
    stat, p = chisquare(counts)
    return float(stat), float(p)


def audit_bitstream(source: str, bitstream: str, alpha: float = 0.05) -> AuditReport:
    """Balance + Shannon entropy + Chi-square uniformity + Runs independence."""
    n = len(bitstream)
    if n < 20 or any(ch not in "01" for ch in bitstream):
        raise ValueError(f"Source {source!r} needs at least 20 binary observations.")
    n1 = bitstream.count("1")
    n0 = n - n1
    h = shannon_entropy_per_bit(bitstream)
    chi2, chi_p = chisquare([n0, n1], f_exp=[n / 2.0, n / 2.0])
    runs, z, runs_p = wald_wolfowitz_runs_test(bitstream)
    # Frequency and runs tests examine different hypotheses; entropy is descriptive.
    if chi_p <= alpha:
        verdict = "FAIL (Frequency)"
    elif min(n0, n1) < 10:
        verdict = "INCONCLUSIVE (Runs sample)"
    elif runs_p <= alpha:
        verdict = "FAIL (Runs)"
    else:
        verdict = "PASS"
    return AuditReport(
        source=source, length=n,
        zero_pct=100.0 * n0 / n, one_pct=100.0 * n1 / n,
        shannon_entropy=h, chi2_stat=float(chi2), chi2_p_value=float(chi_p),
        runs_count=runs, runs_z_score=z, runs_p_value=runs_p,
        verdict=verdict,
    )


def _fmt_p(p: float) -> str:
    return f"{p:.4f}" if p >= 1e-4 else "< 0.0001"


def format_audit_table(reports: list[AuditReport]) -> str:
    """Markdown summary table."""
    lines = [
        "| Randomness Source | Bits | 0 / 1 Balance | Shannon Entropy | Chi-Square p | Runs Test p | Audit Verdict |",
        "| :--- | ---: | :--- | ---: | ---: | ---: | :--- |",
    ]
    for r in reports:
        lines.append(
            f"| {r.source} | {r.length:,} | {r.zero_pct:.2f}% / {r.one_pct:.2f}% | "
            f"{r.shannon_entropy:.4f} | {_fmt_p(r.chi2_p_value)} | {_fmt_p(r.runs_p_value)} | {r.verdict} |"
        )
    return "\n".join(lines)
