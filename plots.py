"""Matplotlib figures for the QRNG report (saved as PNG into outputs/)."""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")                     # headless-safe; files are saved, not shown
import matplotlib.pyplot as plt
import numpy as np

COL = {"ideal": "#2563eb", "classical": "#64748b", "noisy": "#dc2626", "debiased": "#16a34a"}
SRC_COLORS = [COL["ideal"], COL["classical"], COL["noisy"], COL["debiased"]]


def _style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def save_circuit_images(circuits: dict, outdir: Path) -> None:
    """Save text + image diagrams. Uses Qiskit's mpl drawer, falls back to a text render."""
    for name, qc in circuits.items():
        (outdir / f"{name}.txt").write_text(str(qc.draw("text")), encoding="utf-8")
        try:
            fig = qc.draw("mpl", style="iqp")
        except Exception:
            txt = str(qc.draw("text"))
            fig, ax = plt.subplots(figsize=(9, 0.28 * (txt.count("\n") + 2)))
            ax.axis("off")
            ax.text(0, 1, txt, family="monospace", va="top", fontsize=10)
        fig.savefig(outdir / f"{name}.png", dpi=200, bbox_inches="tight")
        plt.close(fig)


def plot_benchmark(reports, path: Path) -> None:
    labels = ["Ideal\nQuantum", "Classical\nPRNG", "Raw Noisy\nSimulation", "Von Neumann\n(simulated)"]
    x = np.arange(len(reports))
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6))

    ax = axes[0]
    ax.bar(x, [r.zero_pct for r in reports], color=SRC_COLORS, label="% zeros")
    ax.axhline(50, ls="--", c="k", lw=1)
    for i, r in enumerate(reports):
        ax.text(i, r.zero_pct + 0.4, f"{r.zero_pct:.1f}%", ha="center", fontsize=9)
    ax.set_ylim(min(40, min(r.zero_pct for r in reports)-3), max(60, max(r.zero_pct for r in reports)+3)); ax.set_ylabel("Share of 0 bits (%)")
    ax.set_title("0-bit share (ideal = 50%)")

    ax = axes[1]
    ax.bar(x, [r.shannon_entropy for r in reports], color=SRC_COLORS)
    ax.axhline(1.0, ls="--", c="k", lw=1)
    ax.set_ylim(max(0, min(0.98, min(r.shannon_entropy for r in reports)-0.005)), 1.002); ax.set_ylabel("bits per bit")
    ax.set_title("Shannon entropy (max = 1)")

    ax = axes[2]
    w = 0.38
    chi = [max(r.chi2_p_value, 1e-30) for r in reports]
    runs = [max(r.runs_p_value, 1e-30) for r in reports]
    ax.bar(x - w / 2, chi, w, color="#7c3aed", label="Chi-square p")
    ax.bar(x + w / 2, runs, w, color="#f59e0b", label="Runs p")
    ax.axhline(0.05, ls="--", c="k", lw=1); ax.text(3.45, 0.06, "α = 0.05", ha="right", fontsize=8)
    ax.set_yscale("log"); ax.set_ylim(1e-30, 10)
    ax.set_title("Hypothesis-test p-values"); ax.legend(fontsize=8, loc="lower left")

    for ax in axes:
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.5); _style(ax)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)


def plot_byte_histograms(streams: dict, path: Path) -> None:
    """256-bin histograms of byte values for several sources."""
    colors = [COL["ideal"], COL["noisy"], COL["debiased"]]
    fig, axes = plt.subplots(1, len(streams), figsize=(14, 3.8), sharey=False)
    for ax, (title, data), c in zip(np.atleast_1d(axes), streams.items(), colors):
        counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
        ax.bar(range(256), counts, width=1.0, color=c)
        ax.axhline(len(data) / 256, ls="--", c="k", lw=1)
        ax.set_title(f"{title}\n({len(data):,} bytes)", fontsize=10)
        ax.set_xlabel("byte value (0-255)"); ax.set_ylabel("count"); _style(ax)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)


def plot_rejection_vs_modulo(rolls: list[int], path: Path) -> None:
    """Left: exact modulo bias for 0..255 % 6. Right: rejection-sampled dice histogram."""
    exact = np.bincount(np.arange(256) % 6, minlength=6)
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4))
    a.bar(range(1, 7), exact, color=COL["noisy"])
    a.set_title("Modulo method: byte % 6 (exact counts)\n256 = 42×6 + 4 → faces 1-4 favoured")
    a.set_ylim(40, 44.5)
    for i, v in enumerate(exact):
        a.text(i + 1, v + 0.1, str(v), ha="center")
    cnt = np.bincount(np.asarray(rolls, dtype=int), minlength=7)[1:]
    b.bar(range(1, 7), cnt, color=COL["debiased"])
    b.axhline(len(rolls) / 6, ls="--", c="k", lw=1)
    b.set_title(f"Rejection sampling: {len(rolls):,} simulated dice rolls")
    for ax in (a, b):
        ax.set_xlabel("die face"); ax.set_ylabel("count"); _style(ax)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)


def plot_noise_sweep(rows: list[dict], path: Path) -> None:
    p = [r["p1_to_0"] * 100 for r in rows]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(14, 4))
    a.plot(p, [r["raw_zero_pct"] for r in rows], "o-", c=COL["noisy"], label="raw")
    a.plot(p, [r["vn_zero_pct"] for r in rows], "s-", c=COL["debiased"], label="Von Neumann")
    a.axhline(50, ls="--", c="k", lw=1); a.set_ylabel("0-bit share (%)"); a.legend()
    a.set_title("Bias vs readout error")
    b.semilogy(p, [max(r["raw_chi_p"], 1e-60) for r in rows], "o-", c=COL["noisy"], label="raw")
    b.semilogy(p, [r["vn_chi_p"] for r in rows], "s-", c=COL["debiased"], label="Von Neumann")
    b.axhline(0.05, ls="--", c="k", lw=1); b.set_ylim(1e-60, 10); b.set_yticks([1e-60,1e-45,1e-30,1e-15,1]); b.set_ylabel("Chi-square p-value"); b.legend()
    b.set_title("Uniformity test vs readout error")
    c.plot(p, [r["retention_pct"] for r in rows], "o-", c="#7c3aed", label="measured")
    c.plot(p, [r["theory_retention_pct"] for r in rows], "--", c="k", label="theory p(1-p)")
    c.set_ylabel("bits kept (%)"); c.legend(); c.set_title("Von Neumann retention")
    for ax in (a, b, c):
        ax.set_xlabel("P(1 misread as 0) (%)"); _style(ax)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)


def plot_negative_control(items: list[tuple[str, object]], path: Path) -> None:
    """Why chi-square alone is not enough: alternating 0101... passes it but fails Runs."""
    fig, ax = plt.subplots(figsize=(7.5, 4))
    names = [n for n, _ in items]
    x = np.arange(len(items)); w = 0.38
    ax.bar(x - w / 2, [max(r.chi2_p_value, 1e-12) for _, r in items], w, color="#7c3aed", label="Chi-square p")
    ax.bar(x + w / 2, [max(r.runs_p_value, 1e-12) for _, r in items], w, color="#f59e0b", label="Runs p")
    ax.axhline(0.05, ls="--", c="k", lw=1)
    ax.set_yscale("log"); ax.set_ylim(1e-12, 3)
    ax.set_xticks(x); ax.set_xticklabels(names, fontsize=9)
    ax.set_title("Negative control: balance is not randomness"); ax.legend(loc="lower left"); _style(ax)
    fig.tight_layout(); fig.savefig(path, dpi=200); plt.close(fig)
