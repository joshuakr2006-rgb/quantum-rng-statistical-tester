| Randomness Source | Bits | 0 / 1 Balance | Shannon Entropy | Chi-Square p | Runs Test p | Audit Verdict |
| :--- | ---: | :--- | ---: | ---: | ---: | :--- |
| Ideal Quantum Simulator | 16,384 | 49.54% / 50.46% | 0.9999 | 0.2350 | 0.0692 | PASS |
| Classical PRNG (random) | 16,384 | 49.80% / 50.20% | 1.0000 | 0.6171 | 0.3721 | PASS |
| Raw Noisy QPU Simulation | 65,536 | 54.64% / 45.36% | 0.9938 | < 0.0001 | 0.3301 | FAIL (Frequency) |
| Post-Processed Simulation (Von Neumann) | 16,172 | 50.12% / 49.88% | 1.0000 | 0.7651 | 0.4413 | PASS |

| Randomness Source | Bits | 0 / 1 Balance | Shannon Entropy | Chi-Square p | Runs Test p | Audit Verdict |
| :--- | ---: | :--- | ---: | ---: | ---: | :--- |
| Bonus: Simulated T1 relaxation + readout | 65,536 | 58.55% / 41.45% | 0.9788 | < 0.0001 | 0.0212 | FAIL (Frequency) |
| Bonus: Simulated T1 + readout after Von Neumann | 16,042 | 50.63% / 49.37% | 0.9999 | 0.1107 | 0.5619 | PASS |
