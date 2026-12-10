# Frozen solver configuration (2026-12-10, chosen on dev only, before any test or real-data run)

- **Solver.** `src/wordsa.c`: character quadgrams plus λ × word log-probability, with an OCR one-substitution tolerance (penalty 1.5). Search uses parallel tempering with 8 replicas.
- **Language model.** Built from 592,820 clean lines of *New York Herald* OCR (batch dlc_houseleek_ver01): 46M letters, 59,631 words.
- **Selection.** Families are mono, Vigenère p1–8 and Beaufort p1–8. The winner maximises score − PEN × key parameters.
- **Frozen values.** λ = 2.0, PEN = 3.0, effort = 1.0 (mono 4 restarts × 600 sweeps; poly 2 × 300 per period).
- **Dev result** (60 items, key recovery: ≥ 90% of letters correct on the clean ciphertext): 56/60. The λ = 4 probe also gave 56/60.
- **Benchmark plaintexts.** PERSONAL ads from a different batch (dlc_juneberry_ver01), with a dev/test split by ad.
- **Independent benchmark.** Clay (1881) is never used in training or tuning.
