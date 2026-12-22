"""OPTIONAL: run the QRNG circuit on a real IBM Quantum processor, then audit the shot log.

Setup (once):  pip install -r requirements-ibm.txt
               save your IBM Quantum API key:  QiskitRuntimeService.save_account(token="<KEY>", overwrite=True)
Run on QPU:    python ibm_hardware.py run --shots 2048
Audit a log:   python ibm_hardware.py analyze outputs/ibm_shots.json     (works offline, no account needed)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from post_processor import von_neumann_extract
from qrng_circuit import build_qrng_circuit
from stats_validator import audit_bitstream, format_audit_table


def run_on_qpu(num_qubits: int, shots: int, out: Path) -> None:
    from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
    from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2

    service = QiskitRuntimeService()                       # uses saved account
    backend = service.least_busy(operational=True, simulator=False, min_num_qubits=num_qubits)
    print("Backend:", backend.name)
    qc = build_qrng_circuit(num_qubits)
    isa = generate_preset_pass_manager(optimization_level=1, backend=backend).run(qc)
    result = SamplerV2(mode=backend).run([isa], shots=shots).result()[0]
    bitstrings = result.data.c.get_bitstrings()            # per-shot, chronological
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"backend": backend.name, "num_qubits": num_qubits,
                               "shots": shots, "bitstrings": bitstrings}), encoding="utf-8")
    print(f"Saved {len(bitstrings)} shots to {out}")
    analyze(out)


def analyze(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = "".join(s.replace(" ", "") for s in data["bitstrings"])
    reports = [audit_bitstream(f"Real QPU raw ({data.get('backend', '?')})", raw),
               audit_bitstream("Real QPU + Von Neumann", von_neumann_extract(raw))]
    print(format_audit_table(reports))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--qubits", type=int, default=8)
    r.add_argument("--shots", type=int, default=2048); r.add_argument("--out", default="outputs/ibm_shots.json")
    a = sub.add_parser("analyze"); a.add_argument("path")
    args = ap.parse_args()
    run_on_qpu(args.qubits, args.shots, Path(args.out)) if args.cmd == "run" else analyze(Path(args.path))
