# Project 11 — True Quantum Random Number Generator (QRNG) & Statistical Tester

**1M1B Quantum Computing Virtual Internship | Intermediate | Joshua K R**

An educational Python implementation of quantum measurement sampling, classical randomness comparison, simulated quantum noise, statistical auditing and randomness post-processing. No external dataset or paid service is required.

## What the project demonstrates

- A single-qubit quantum coin flip and a parallel eight-qubit Hadamard circuit (one byte per shot).
- Ideal Qiskit StatevectorSampler and noisy AerSimulator, retaining the order of sampled shots.
- Comparison with Python's seeded Mersenne Twister PRNG at the same ideal sample size.
- Bit balance, binary Shannon entropy, Pearson chi-square and Wald–Wolfowitz runs tests; optional byte-level chi-square.
- Asymmetric readout error, thermal relaxation, Von Neumann extraction, and a readout-parameter sweep.
- Rejection-sampled bounded integers, demo hexadecimal tokens and a deterministic alternating negative control.

**Scope:** Fixed-seed simulator experiments are reproducible, not physical entropy. A live quantum processor would be needed to investigate physical entropy; statistical tests alone cannot certify cryptographic security. Never use the generated demo tokens as actual secrets.

## Reproduce (Windows / VS Code)

Install Python 3.12 (the supplied results were reproduced under 3.12.16). Extract the archive, open the inner `qrng_project11` folder in VS Code, and run in its PowerShell terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py
```

The commands do not require PowerShell activation. Select `.venv\Scripts\python.exe` in VS Code's Python interpreter picker if using its Run button.

On macOS/Linux, use `python3 -m venv .venv` then replace the Windows Python path with `.venv/bin/python`.

To explore another configuration:

```powershell
.\.venv\Scripts\python.exe main.py --qubits 4 --ideal-shots 1024 --noisy-shots 4096 --outdir outputs_4qubit
```

The fixed seed (42) allows comparisons. Versions and settings are recorded in `outputs/results.json`; different versions or seeds may change the observed p-values.

## Implementation

| Module | Responsibility |
| --- | --- |
| `qrng_circuit.py` | Hadamard circuits, ideal and noisy execution, ordered shot memory |
| `stats_validator.py` | Classical baseline and statistical tests |
| `post_processor.py` | Von Neumann debiasing and finite bit pool with rejection sampling |
| `plots.py` | Circuit diagrams and data visualizations |
| `main.py` | Runs the experiment and exports the evidence |
| `ibm_hardware.py` | Optional, untested here: real IBM Quantum run or saved shot-log analysis |
| `tests/test_qrng.py` | Regression and unit tests |

## Method and interpretation

Prepare |0⟩, apply Hadamard H, measure in the computational basis. Ideal probabilities are P(0) = P(1) = 1/2. Repeat on eight independent qubits and flatten the shot records in their returned order.

Asymmetric readout with P(measure 0 | state 1) = 0.10 and P(measure 1 | state 0) = 0.01 yields theoretical P(0) = (0.99 + 0.10)/2 = 0.545.

For IID bits with P(0) = p, the Von Neumann scheme emits 0 for 01, 1 for 10, discards 00/11. Both accepted pair types have probability p(1-p), so the output is balanced in theory. Expected retained bits per raw bit = p(1-p), about 24.8% at p=0.545. This method assumes independent bits with the same bias and does not correct arbitrary correlations or drift.

At significance level 0.05, the chi-square test checks 50/50 balance. The runs test checks the number of successive runs conditional on counts. Shannon entropy describes the frequency distribution; it is not a standalone proof of randomness. PASS means both tests failed to reject their null hypotheses in this sample. A fair stream may fail occasionally by chance; no test here proves unpredictability.

## Reproduced default experiment

8 qubits, 2,048 ideal shots, 8,192 noisy shots, seed 42. See the exact output table in [outputs/audit_table.md](outputs/audit_table.md).

| Source | Bits | Zeros | Entropy (bits/bit) | Chi-square p | Runs p | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Ideal simulator | 16,384 | 49.54% | 0.9999 | 0.2350 | 0.0692 | PASS |
| Classical PRNG | 16,384 | 49.80% | 1.0000 | 0.6171 | 0.3721 | PASS |
| Raw noisy simulation | 65,536 | 54.64% | 0.9938 | <0.0001 | 0.3301 | FAIL (Frequency) |
| Von Neumann simulation | 16,172 | 50.12% | 1.0000 | 0.7651 | 0.4413 | PASS |

![Benchmark](outputs/qrng_benchmark.png)

The raw stream failed the frequency test but passed the runs test. Debiasing brought its observed zeros from 54.64% to 50.12%, retaining 24.68% of input bits. A 50/50 repeating alternating stream passes chi-square but fails runs, showing why a balance check alone is insufficient. 13 tests passed in the verification environment.

Additional evidence: [circuit](outputs/circuit_8qubit.png), [byte histograms](outputs/byte_histograms.png), [noise sweep](outputs/noise_sweep.png), [dice experiment](outputs/dice_rejection_vs_modulo.png), [negative control](outputs/negative_control.png), [console log](outputs/run_log.txt), [unit test log](outputs/test_log.txt), [JSON results](outputs/results.json).

## References and AI disclosure

- 1M1B Quantum Computing Internship Handbook, Project 11 (provided in internship materials).
- Qmunity Tutorials, Quantum Random Number Generator notebook (reference named in the handbook).
- IBM Quantum documentation: https://quantum.cloud.ibm.com/docs/
- Qiskit Aer documentation: https://qiskit.github.io/qiskit-aer/
- SciPy statistical functions: https://docs.scipy.org/doc/scipy/reference/stats.html
- Original code package and conversation include AI-generated scaffolding. ChatGPT assisted with code review, corrections, additional tests, reproduced simulation runs, documentation and presentation preparation. Joshua should personally review, execute and explain the implementation and confirm this acknowledgement before submission.

Actual QPU operation is optional and was not performed in this verification. If experimenting later, install `requirements-ibm.txt`, configure credentials locally, and never upload an IBM API token.
