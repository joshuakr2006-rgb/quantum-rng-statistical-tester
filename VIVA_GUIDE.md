# Project 11: Quick viva preparation

**One-minute explanation:** This project simulates a quantum coin flip with a Hadamard gate and a Z-basis measurement. Extending to eight independent qubits gives eight bits in each shot. I compare the simulated bits against Python's PRNG using frequency, Shannon entropy and runs tests. With asymmetric readout noise, the zero share increased to 54.64%. Von Neumann extraction reduced it to 50.12%, retaining 24.68% of bits. I demonstrate unbiased bounded integer generation using rejection sampling and an alternating control to show the limits of balance tests. All measured results are simulator-based, not physical or cryptographically secure entropy.

## Questions to practice

1. **What is a qubit?** A quantum state described by amplitudes for basis states |0⟩ and |1⟩.
2. **Why Hadamard?** H|0⟩ = (|0⟩ + |1⟩)/√2; the measurement has equal probabilities in the ideal model.
3. **Why eight qubits?** Eight independent measurements give one byte per shot. Ideal probability for each byte is 1/256.
4. **Are the qubits entangled?** No. The circuit uses only local gates and measurements. Its ideal state is a product state.
5. **What is a shot?** A single execution of the prepared circuit and measurement of its qubits.
6. **Why preserve shot order?** Runs test examines contiguous sequences; counts discard order.
7. **What is the PRNG?** A deterministic algorithm whose output appears random. Python's random module uses Mersenne Twister and is used here only as a baseline.
8. **What is chi-square?** A goodness-of-fit test asking whether observed counts are consistent with expected equal counts.
9. **What does the runs test measure?** Whether the sequence has a compatible number of runs of identical values, conditional on 0/1 totals.
10. **What does p > 0.05 mean?** No significant evidence against that test's null hypothesis at 5%; it does not prove randomness.
11. **What is Shannon entropy?** Frequency-based uncertainty: H = -p log2(p) - (1-p) log2(1-p); a balanced binary distribution has one bit per bit, even if the sequence is deterministic.
12. **Why simulate asymmetry?** A measurement can record a 1 as 0 more often than the reverse. With rates 10% and 1%, theoretical zero share is 54.5%.
13. **How does Von Neumann work?** Examine non-overlapping pairs. 01 emits 0; 10 emits 1; 00 and 11 are discarded. IID constant-bias pairs are equally likely to be 01 or 10.
14. **Why is retention near 25%?** Two raw bits per pair, only 2p(1-p) pairs accepted; therefore p(1-p) output bits/raw bit.
15. **Why rejection sampling?** Modulo 6 of uniform 0–255 gives four faces 43 possibilities and two 42. Drawing three bits and rejecting 6 and 7 avoids this imbalance.
16. **Does simulation generate true quantum entropy?** No. Seeded simulation samples with classical algorithms, even though it models quantum probabilities.
17. **Can the demo tokens be used for cryptocurrency or passwords?** No. They are seeded simulator examples. A secure system needs validated entropy and cryptographic safeguards.
18. **What is your strongest result?** The noisy simulation zero share shifts from 54.64% to 50.12%; the frequency-test p-value shifts from <0.0001 to 0.7651.
19. **What did negative control teach?** Alternating 0101 has perfect balance, yet the runs test rejects it. Statistical balance does not establish unpredictability.
20. **Limitations?** No live QPU data, IID/stationary assumptions, extraction overhead, limited statistical tests, finite sample and one default seed.
21. **How could the project improve?** Test independent seeds, benchmark live hardware, study correlations per qubit, validate an appropriate entropy extractor and perform additional tests.
22. **How do you run it?** Install pinned dependencies, run python main.py and python -m unittest discover -s tests -v, inspect outputs/.
