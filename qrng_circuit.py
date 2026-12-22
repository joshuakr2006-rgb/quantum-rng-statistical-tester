"""Quantum circuit builder, noise model and chronological shot samplers (Project 11: QRNG).

Stage 1 (Circuit Construction) and Stage 2 (Backend Execution) of the architecture.
All samplers return ONE concatenated bitstring in chronological shot order
(never from aggregated counts, which would destroy sequence information).
"""

from __future__ import annotations

from typing import Optional

from qiskit import QuantumCircuit
from qiskit.primitives import StatevectorSampler
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, ReadoutError, thermal_relaxation_error


# --------------------------------------------------------------------------- #
# Stage 1: circuits
# --------------------------------------------------------------------------- #
def build_single_qubit_circuit() -> QuantumCircuit:
    """1-qubit quantum coin flip: H|0> = |+>, then measure in the Z basis."""
    qc = QuantumCircuit(1, 1)
    qc.h(0)
    qc.measure(0, 0)
    return qc


def build_qrng_circuit(num_qubits: int = 8) -> QuantumCircuit:
    """n-qubit parallel Hadamard register -> one uniform n-bit word per shot."""
    if num_qubits < 1:
        raise ValueError("num_qubits must be at least 1.")
    qc = QuantumCircuit(num_qubits, num_qubits)
    qc.h(range(num_qubits))          # H^{(x)n}|0...0> = uniform superposition over 2^n values
    qc.barrier()
    qc.measure(range(num_qubits), range(num_qubits))
    return qc


# --------------------------------------------------------------------------- #
# Stage 2a: ideal execution (Qiskit v2 StatevectorSampler)
# --------------------------------------------------------------------------- #
def _bitstrings_from_pub_result(pub_result) -> list[str]:
    """Per-shot, chronological bitstrings from a SamplerV2 PubResult."""
    data = pub_result.data
    for name in dir(data):
        if name.startswith("_"):
            continue
        obj = getattr(data, name)
        if hasattr(obj, "get_bitstrings"):
            return [s.replace(" ", "") for s in obj.get_bitstrings()]
    raise RuntimeError("No BitArray with get_bitstrings() found in sampler output.")


def sample_ideal_bits(num_qubits: int = 8, shots: int = 2048, seed: Optional[int] = 42) -> str:
    """Noiseless sampling with StatevectorSampler; returns chronological bitstream."""
    qc = build_qrng_circuit(num_qubits)
    sampler = StatevectorSampler(seed=seed)
    result = sampler.run([qc], shots=shots).result()[0]
    return "".join(_bitstrings_from_pub_result(result))


# --------------------------------------------------------------------------- #
# Stage 2b: noisy execution (qiskit-aer)
# --------------------------------------------------------------------------- #
def build_noise_model(
    p1_to_0: float = 0.10,
    p0_to_1: float = 0.01,
    t1_us: Optional[float] = None,
    t2_us: Optional[float] = None,
    relax_time_us: float = 0.0,
) -> NoiseModel:
    """Hardware-like noise model.

    * Asymmetric readout error: P(read 0 | true 1) = p1_to_0, P(read 1 | true 0) = p0_to_1.
    * Optional T1/T2 thermal relaxation applied after each H gate for `relax_time_us`
      (models the delay between state preparation and measurement). Excited-state
      population decays toward |0>, adding more 0-bias.
    """
    nm = NoiseModel()
    nm.add_all_qubit_readout_error(
        ReadoutError([[1.0 - p0_to_1, p0_to_1], [p1_to_0, 1.0 - p1_to_0]])
    )
    if t1_us is not None and relax_time_us > 0:
        t2 = t2_us if t2_us is not None else t1_us
        t2 = min(t2, 2.0 * t1_us)                      # physical constraint T2 <= 2*T1
        relax = thermal_relaxation_error(t1_us * 1e3, t2 * 1e3, relax_time_us * 1e3)  # ns
        nm.add_all_qubit_quantum_error(relax, ["h"])
    return nm


def sample_noisy_qpu_bits(
    num_qubits: int = 8,
    shots: int = 4096,
    p1_to_0: float = 0.10,
    p0_to_1: float = 0.01,
    t1_us: Optional[float] = None,
    t2_us: Optional[float] = None,
    relax_time_us: float = 0.0,
    seed: Optional[int] = 42,
) -> str:
    """Noisy AerSimulator run with per-shot memory (chronological bitstream)."""
    qc = build_qrng_circuit(num_qubits)
    nm = build_noise_model(p1_to_0, p0_to_1, t1_us, t2_us, relax_time_us)
    sim = AerSimulator(noise_model=nm, seed_simulator=seed)
    memory = sim.run(qc, shots=shots, memory=True).result().get_memory(qc)
    return "".join(s.replace(" ", "") for s in memory)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def bits_to_bytes(bitstream: str) -> bytes:
    """Pack complete 8-bit chunks of a bitstream into bytes."""
    usable = (len(bitstream) // 8) * 8
    return bytes(int(bitstream[i : i + 8], 2) for i in range(0, usable, 8))


if __name__ == "__main__":
    print("Single-qubit coin flip:")
    print(build_single_qubit_circuit().draw("text"))
    print("4-qubit register:")
    print(build_qrng_circuit(4).draw("text"))
    print("16 ideal shots x 4 qubits:", sample_ideal_bits(4, 16, seed=7))
