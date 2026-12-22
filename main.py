"""End-to-end runner for Project 11: True QRNG & Statistical Tester.

Usage (from the project folder, venv active):
    python main.py                       # full pipeline, writes everything to ./outputs
    python main.py --qubits 4 --ideal-shots 1024 --noisy-shots 4096
"""

from __future__ import annotations

import argparse
import json
import platform
from importlib.metadata import version
from collections import Counter
from pathlib import Path

import numpy as np

import plots
from post_processor import QuantumEntropyAPI, von_neumann_extract
from qrng_circuit import (
    bits_to_bytes, build_qrng_circuit, build_single_qubit_circuit,
    sample_ideal_bits, sample_noisy_qpu_bits,
)
from stats_validator import (
    audit_bitstream, byte_uniformity_test, format_audit_table, generate_classical_prng_bits,
)


def noise_sweep(num_qubits: int, shots: int, seed: int, p01: float = 0.01) -> list[dict]:
    rows = []
    for p10 in (0.0, 0.02, 0.05, 0.10, 0.15, 0.20):
        raw = sample_noisy_qpu_bits(num_qubits, shots, p1_to_0=p10, p0_to_1=p01, seed=seed)
        vn = von_neumann_extract(raw)
        ra, va = audit_bitstream("raw", raw), audit_bitstream("vn", vn)
        p0 = 0.5 * ((1 - p01) + p10)                      # theoretical P(read 0)
        rows.append({
            "p1_to_0": p10, "raw_zero_pct": ra.zero_pct, "raw_chi_p": ra.chi2_p_value,
            "vn_zero_pct": va.zero_pct, "vn_chi_p": va.chi2_p_value, "vn_len": len(vn),
            "retention_pct": 100.0 * len(vn) / len(raw),
            "theory_retention_pct": 100.0 * p0 * (1 - p0),  # each pair kept w.p. 2p(1-p), 1 bit per 2 raw
        })
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description="Project 11: Quantum RNG & statistical tester")
    ap.add_argument("--qubits", type=int, default=8, help="qubits per shot (8 = 1 byte/shot)")
    ap.add_argument("--ideal-shots", type=int, default=2048)
    ap.add_argument("--noisy-shots", type=int, default=8192)
    ap.add_argument("--p1-to-0", type=float, default=0.10, help="P(read 0 | state 1)")
    ap.add_argument("--p0-to-1", type=float, default=0.01, help="P(read 1 | state 0)")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", default="outputs")
    args = ap.parse_args()

    if not 1 <= args.qubits <= 16 or args.ideal_shots * args.qubits < 20 or args.noisy_shots * args.qubits < 2000:
        ap.error("Use 1–16 qubits, >=20 ideal bits and >=2,000 noisy bits.")
    if not all(0 <= p <= 1 for p in (args.p1_to_0, args.p0_to_1)):
        ap.error("Readout probabilities must be in [0,1].")
    out = Path(__file__).resolve().parent / args.outdir
    out.mkdir(parents=True, exist_ok=True)
    n = args.qubits

    # ---- circuits ---------------------------------------------------------
    c1, cn = build_single_qubit_circuit(), build_qrng_circuit(n)
    print("=== Circuits ===")
    print("1-qubit coin flip:\n", c1.draw("text"))
    print(f"{n}-qubit register:\n", cn.draw("text"))
    plots.save_circuit_images({"circuit_1qubit": c1, f"circuit_{n}qubit": cn}, out)

    # ---- generate the four randomness sources --------------------------------
    ideal = sample_ideal_bits(n, args.ideal_shots, args.seed)
    classical = generate_classical_prng_bits(len(ideal), args.seed)
    noisy = sample_noisy_qpu_bits(n, args.noisy_shots, args.p1_to_0, args.p0_to_1, seed=args.seed)
    debiased = von_neumann_extract(noisy)
    # bonus: thermal relaxation (T1=50us, 5us idle before readout) on top of readout error
    thermal = sample_noisy_qpu_bits(n, args.noisy_shots, args.p1_to_0, args.p0_to_1,
                                    t1_us=50, t2_us=40, relax_time_us=5, seed=args.seed)

    if min(len(debiased), len(von_neumann_extract(thermal))) < 20:
        ap.error("Too few extracted bits for statistical testing; increase shots or reduce extreme noise.")

    reports = [
        audit_bitstream("Ideal Quantum Simulator", ideal),
        audit_bitstream("Classical PRNG (random)", classical),
        audit_bitstream("Raw Noisy QPU Simulation", noisy),
        audit_bitstream("Post-Processed Simulation (Von Neumann)", debiased),
    ]
    extra = [
        audit_bitstream("Bonus: Simulated T1 relaxation + readout", thermal),
        audit_bitstream("Bonus: Simulated T1 + readout after Von Neumann", von_neumann_extract(thermal)),
    ]
    table = format_audit_table(reports)
    print("\n=== Statistical audit ===\n" + table)
    print("\n" + format_audit_table(extra))
    kept = 100.0 * len(debiased) / len(noisy)
    print(f"\nVon Neumann retention: {len(debiased):,}/{len(noisy):,} raw bits ({kept:.2f}%)")

    # ---- byte-level uniformity (2^8 bins) -----------------------------------
    byte_streams = {"Ideal quantum": bits_to_bytes(ideal),
                    "Raw noisy QPU": bits_to_bytes(noisy),
                    "Von Neumann QPU": bits_to_bytes(debiased)}
    byte_rows = {}
    if n == 8:
        print("\n=== Byte-level chi-square (256 bins) ===")
        for k, v in byte_streams.items():
            if len(v) < 1280:
                print(f"  {k}: skipped (requires 1,280 bytes)")
                continue
            stat, p = byte_uniformity_test(v)
            byte_rows[k] = {"bytes": len(v), "chi2": stat, "p": p}
            print(f"  {k:<16} {len(v):>6,} bytes   chi2={stat:8.1f}   p={p:.4g}")
        plots.plot_byte_histograms(byte_streams, out / "byte_histograms.png")

    # ---- utility API: dice with rejection sampling, hex keys ------------------
    # Split the pool so rejection sampling cannot consume the demo-token bits.
    reserve = min(512, len(debiased) // 2)
    dice_api = QuantumEntropyAPI(debiased[:-reserve])
    token_api = QuantumEntropyAPI(debiased[-reserve:])
    rolls = []
    for _ in range(min(3000, dice_api.remaining_bits // 8)):
        try:
            rolls.append(dice_api.randint_rejection(1, 6))
        except RuntimeError:
            break
    print("\nDice rolls (1-6), first 12:", rolls[:12])
    print("Dice face counts:", dict(sorted(Counter(rolls).items())))
    keys = []
    while len(keys) < 3 and token_api.remaining_bits >= 256:
        keys.append(token_api.hex_token(16))
    print("128-bit demo hex tokens (NOT cryptographic keys):")
    for k in keys:
        print("  ", k)
    demo_integer = None
    try:
        demo_integer = token_api.randint_rejection(100, 200)
    except RuntimeError:
        pass
    print("Demo integer in [100, 200]:", demo_integer)
    plots.plot_rejection_vs_modulo(rolls, out / "dice_rejection_vs_modulo.png")

    # ---- negative control: Chi-square alone is fooled ---------------------------
    alt = audit_bitstream("Alternating 0101...", "01" * (len(ideal) // 2))
    print(f"\nNegative control (0101...): chi2 p={alt.chi2_p_value:.3f}, runs p={alt.runs_p_value:.2g}, {alt.verdict}")
    plots.plot_negative_control([("Ideal quantum", reports[0]), ("Alternating\n0101...", alt)],
                                out / "negative_control.png")

    # ---- noise sweep ------------------------------------------------------------
    sweep = noise_sweep(n, args.noisy_shots, args.seed, args.p0_to_1)
    plots.plot_noise_sweep(sweep, out / "noise_sweep.png")
    plots.plot_benchmark(reports, out / "qrng_benchmark.png")

    # ---- persist results ----------------------------------------------------------
    (out / "audit_table.md").write_text(table + "\n\n" + format_audit_table(extra) + "\n", encoding="utf-8")
    (out / "results.json").write_text(json.dumps({
        "config": vars(args),
        "environment": {"python": platform.python_version(), **{lib: version(lib) for lib in ("qiskit", "qiskit-aer", "numpy", "scipy", "matplotlib", "pylatexenc")}},
        "negative_control": alt.to_dict(),
        "demo_hex_tokens": keys, "demo_integer": demo_integer,
        "notes": "Seeded simulator outputs, not physical or cryptographic entropy.", "audit": [r.to_dict() for r in reports],
        "bonus_audit": [r.to_dict() for r in extra], "byte_chi_square": byte_rows,
        "von_neumann_retention_pct": kept, "dice_counts": dict(sorted(Counter(rolls).items())),
        "noise_sweep": sweep,
    }, indent=2), encoding="utf-8")
    print(f"\nAll figures and tables saved in: {out}")


if __name__ == "__main__":
    main()
