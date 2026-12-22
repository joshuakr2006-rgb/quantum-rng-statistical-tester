"""Unit tests: run with `python -m unittest discover -s tests -v` (or VS Code Testing panel)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from post_processor import QuantumEntropyAPI, von_neumann_extract
from qrng_circuit import build_qrng_circuit, sample_ideal_bits, sample_noisy_qpu_bits
from stats_validator import audit_bitstream, shannon_entropy_per_bit, wald_wolfowitz_runs_test, byte_uniformity_test


class TestCircuit(unittest.TestCase):
    def test_structure(self):
        qc = build_qrng_circuit(8)
        self.assertEqual((qc.num_qubits, qc.num_clbits), (8, 8))
        self.assertEqual(qc.count_ops().get("h"), 8)
        self.assertEqual(qc.count_ops().get("measure"), 8)

    def test_bit_length(self):
        self.assertEqual(len(sample_ideal_bits(8, 100, seed=1)), 800)
        self.assertEqual(len(sample_noisy_qpu_bits(8, 100, seed=1)), 800)

    def test_reproducible(self):
        self.assertEqual(sample_ideal_bits(4, 64, seed=3), sample_ideal_bits(4, 64, seed=3))


class TestStats(unittest.TestCase):
    def test_entropy(self):
        self.assertAlmostEqual(shannon_entropy_per_bit("01" * 100), 1.0)
        self.assertEqual(shannon_entropy_per_bit("0" * 50), 0.0)

    def test_alternating_fools_chi2_but_not_runs(self):
        r = audit_bitstream("alt", "01" * 5000)
        self.assertAlmostEqual(r.chi2_p_value, 1.0)
        self.assertLess(r.runs_p_value, 1e-6)
        self.assertTrue(r.verdict.startswith("FAIL"))

    def test_constant_stream_fails(self):
        self.assertEqual(wald_wolfowitz_runs_test("0" * 100)[2], 0.0)

    def test_inadequate_samples_rejected(self):
        with self.assertRaises(ValueError):
            audit_bitstream("short", "01")
        with self.assertRaises(ValueError):
            byte_uniformity_test(b"abc")

    def test_ideal_quantum_passes(self):
        self.assertEqual(audit_bitstream("q", sample_ideal_bits(8, 2048, seed=42)).verdict, "PASS")


class TestPostProcessing(unittest.TestCase):
    def test_von_neumann_mapping(self):
        self.assertEqual(von_neumann_extract("01" "10" "00" "11" "01"), "010")

    def test_noisy_fails_then_debiased_passes(self):
        raw = sample_noisy_qpu_bits(8, 8192, p1_to_0=0.10, seed=42)
        self.assertTrue(audit_bitstream("raw", raw).verdict.startswith("FAIL"))
        self.assertEqual(audit_bitstream("vn", von_neumann_extract(raw)).verdict, "PASS")

    def test_rejection_sampling_range_and_uniformity(self):
        api = QuantumEntropyAPI(von_neumann_extract(sample_noisy_qpu_bits(8, 8192, seed=7)))
        rolls = [api.randint_rejection(1, 6) for _ in range(1500)]
        self.assertTrue(all(1 <= r <= 6 for r in rolls))
        for face in range(1, 7):                       # each face ~250 +/- generous margin
            self.assertGreater(rolls.count(face), 190)
            self.assertLess(rolls.count(face), 310)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            von_neumann_extract("0x")
        api = QuantumEntropyAPI("01" * 64)
        with self.assertRaises(ValueError):
            api.random_bits(-1)
        with self.assertRaises(ValueError):
            api.hex_token(0)

    def test_hex_token_and_exhaustion(self):
        api = QuantumEntropyAPI("01" * 64)
        self.assertEqual(len(api.hex_token(16)), 32)
        with self.assertRaises(RuntimeError):
            api.hex_token(16)


if __name__ == "__main__":
    unittest.main()
